"""ReadAnyDoc tools: read PDFs, scans and Office files, and pull fields with a page and box for each value.

Setup:
    pip install agno "readanydoc[engine]"
    export ANTHROPIC_API_KEY=...   # the reading model (Claude Haiku by default) and the agent model below
"""

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.readanydoc import ReadAnyDocTools

agent = Agent(
    model=Claude(id="claude-haiku-5-5"),
    tools=[ReadAnyDocTools()],
    markdown=True,
)

agent.print_response(
    "Read invoice.pdf and tell me the invoice number, the total, and which page each is on."
)
