# ReadAnyDoc Tools Cookbook

[ReadAnyDoc](https://github.com/arpitpatel25/ReadAnyDoc) is an open-source (Apache-2.0) document parser. It reads PDFs,
scans, photos and Office files on your machine, with each page read by a vision model on your own model account.

- `parse_document`: the document as Markdown, tables kept as tables
- `extract_fields`: values for the fields you name, each with its page and box on the page

Run with:

```bash
pip install agno "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
python cookbook/91_tools/readanydoc_tools/basic_example.py
```
