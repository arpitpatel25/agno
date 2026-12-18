import json
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

fake = types.ModuleType("readanydoc")
fake.parse = MagicMock()
fake.extract = MagicMock()
sys.modules.setdefault("readanydoc", fake)

from agno.tools.readanydoc import ReadAnyDocTools  # noqa: E402


@pytest.fixture
def tools():
    return ReadAnyDocTools(max_chars=20)


def test_registers_both_tools(tools):
    assert set(tools.functions) == {"parse_document", "extract_fields"}


def test_parse_returns_markdown_and_warnings(tools):
    res = MagicMock(markdown="# Title\n" + "x" * 50, warnings=["page 2 read from text layer"])
    with patch("agno.tools.readanydoc.readanydoc.parse", return_value=res) as p:
        out = tools.parse_document("a.pdf", pages=[1])
    p.assert_called_once()
    assert p.call_args.kwargs["pages"] == [1]
    assert out.startswith("# Title") and "page 2 read from text layer" in out
    assert len(out.split("\n\nWarnings")[0]) == 20


def test_extract_builds_schema_and_returns_json(tools):
    res = MagicMock(data={"total": "42.00"}, citations={"total": [{"page": 1}]}, warnings=[])
    with patch("agno.tools.readanydoc.readanydoc.extract", return_value=res) as e:
        out = json.loads(tools.extract_fields("a.pdf", {"total": "amount due"}))
    schema = e.call_args.args[1]
    assert schema["properties"]["total"]["description"] == "amount due"
    assert e.call_args.kwargs["citations"] is True
    assert out["data"] == {"total": "42.00"}


def test_errors_are_returned_not_raised(tools):
    with patch("agno.tools.readanydoc.readanydoc.parse", side_effect=RuntimeError("boom")):
        assert "boom" in tools.parse_document("missing.pdf")
