import json
from typing import Any, Dict, List, Optional

from agno.utils.log import log_debug, log_error

from agno.tools import Toolkit

try:
    import readanydoc
except ImportError:
    raise ImportError('`readanydoc` not installed. Please install using `pip install "readanydoc[engine]"`')


class ReadAnyDocTools(Toolkit):
    """
    Toolkit for reading documents with ReadAnyDoc (open source, Apache-2.0).

    Reads PDFs, scans, photos and Office files on the local machine. Each page is read by a vision
    model on your own model account (Claude Haiku by default, so set ANTHROPIC_API_KEY), or by a
    self-hosted model through an OpenAI-compatible endpoint.

    Tools:
    - parse_document: the document as Markdown, tables kept as tables.
    - extract_fields: values for the fields you name, each with its page and box on the page.

    Init args:
    - model: vision model used for reading (default "claude-haiku-5-5").
    - mode: "engine" (layout + OCR + model, default) or "model-only" (faster, no positions).
    - max_chars: cut Markdown output to this many characters.
    - parse_options / extract_options: extra keyword arguments for readanydoc.parse / readanydoc.extract.

    Note: a missing API key does not raise. PDFs with a text layer fall back to that text and scans come back
    empty; both tools then return the library's warnings so the agent can tell the user.
    """

    def __init__(
        self,
        model: Optional[str] = None,
        mode: str = "engine",
        max_chars: Optional[int] = None,
        parse_options: Optional[Dict[str, Any]] = None,
        extract_options: Optional[Dict[str, Any]] = None,
        enable_parse_document: bool = True,
        enable_extract_fields: bool = True,
        all: bool = False,
        **kwargs,
    ):
        self.model = model
        self.mode = mode
        self.max_chars = max_chars
        self.parse_options = parse_options or {}
        self.extract_options = extract_options or {}

        tools: List[Any] = []
        if all or enable_parse_document:
            tools.append(self.parse_document)
        if all or enable_extract_fields:
            tools.append(self.extract_fields)

        super().__init__(name="readanydoc_tools", tools=tools, **kwargs)

    def _common(self) -> Dict[str, Any]:
        args: Dict[str, Any] = {"mode": self.mode}
        if self.model:
            args["model"] = self.model
        return args

    def parse_document(self, source: str, pages: Optional[List[int]] = None) -> str:
        """Read a local file (PDF, scan, photo, DOCX, XLSX, PPTX) and return it as Markdown.

        Args:
            source (str): Path to the local file.
            pages (Optional[List[int]]): Only read these pages (1-based). Reads every page if not given.

        Returns:
            str: The document as Markdown (tables as HTML inside it), followed by any warnings, or an error message.
        """
        try:
            log_debug(f"ReadAnyDoc parse: {source}")
            args = {**self._common(), **self.parse_options}
            if pages:
                args["pages"] = pages
            result = readanydoc.parse(source, **args)
            text = result.markdown or ""
            if self.max_chars is not None and len(text) > self.max_chars:
                text = text[: self.max_chars]
            if result.warnings:
                text += "\n\nWarnings from ReadAnyDoc:\n" + "\n".join(f"- {w}" for w in result.warnings)
            return text
        except Exception as e:
            log_error(f"ReadAnyDoc parse failed for {source}: {e}")
            return f"Error reading {source}: {e}"

    def extract_fields(self, source: str, fields: Dict[str, str], instructions: Optional[str] = None) -> str:
        """Pull named values out of a local document, each with the page and box it came from.

        Args:
            source (str): Path to the local file.
            fields (Dict[str, str]): Field names mapped to a short description, for example
                {"invoice_number": "the invoice number", "total": "the amount due, as a number"}.
            instructions (Optional[str]): Extra guidance for the extraction.

        Returns:
            str: JSON with "data" (the values), "citations" (page and box for each value) and "warnings",
                or an error message.
        """
        try:
            log_debug(f"ReadAnyDoc extract: {source} fields={list(fields)}")
            schema = {
                "type": "object",
                "properties": {name: {"type": "string", "description": desc} for name, desc in fields.items()},
            }
            args = {**self._common(), "citations": True, **self.extract_options}
            if instructions:
                args["instructions"] = instructions
            result = readanydoc.extract(source, schema, **args)
            citations = result.citations
            if hasattr(citations, "model_dump"):
                citations = citations.model_dump()
            return json.dumps(
                {"data": result.data, "citations": citations, "warnings": list(result.warnings or [])},
                default=lambda o: o.model_dump() if hasattr(o, "model_dump") else str(o),
            )
        except Exception as e:
            log_error(f"ReadAnyDoc extract failed for {source}: {e}")
            return f"Error extracting from {source}: {e}"
