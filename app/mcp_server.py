"""Lecture 06 glossary and lecture summaries MCP server.

    uv run python -m app.mcp_agent --list-tools
    uv run python -m app.mcp_server --http

The first command lists tools without an API key. The second serves Streamable
HTTP at http://127.0.0.1:8000/mcp.

By default the server waits for input on stdio. MCP clients such as
app.mcp_agent launch it as a subprocess. If run directly, it will wait for input.
The functions registered in Lecture 03 are available through the same protocol
to the learning agent and to other MCP clients.
"""

import argparse
import functools

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from app import tools

COURSE_LECTURES = range(1, 14)  # AIE2026 has 13 lectures

# Server name and description, shown to clients (distinct from the "glossary" key in the configuration file)
server = MCPServer(
    "aie2026-glossary",
    instructions="Provides the glossary and session key points for AIE2026 (AI Engineering Pilot Course).",
)

# Expose the same function as in Lecture 03 as an MCP tool. Its docstring and type hints become the description
server.tool()(tools.search_glossary)

# TODO(Basic homework): expose get_lecture_summary as well
server.tool()(tools.get_lecture_summary)


# Homework (Implementation): publish make_quiz from Lecture 03, with range checks on the server side.
# tools.make_quiz keeps its Lecture 03 behaviour (a plain-text "not found" reply) for the direct agent.
# Over MCP, an out-of-range lecture raises ToolError instead: the SDK returns it as a tool execution
# error (isError: true) whose text the model can read, as the 2025-11-25 spec recommends for bad input.
def quiz_lectures() -> list[int]:
    """Lectures that have at least one glossary term, so make_quiz can build a question."""
    return sorted({e["lecture"] for e in tools.load_glossary()})


@server.tool()
@functools.wraps(tools.make_quiz)  # Same name, docstring and signature as the Lecture 03 tool
def make_quiz(lecture: int) -> str:
    available = ", ".join(str(n) for n in quiz_lectures())
    if lecture not in COURSE_LECTURES:
        raise ToolError(
            f"lecture={lecture} is out of range: AIE2026 has Lectures 1-13. "
            f"Quizzes exist for Lectures {available}. "
            "Retry only with one of those numbers if the learner named it; otherwise ask the learner which one they want."
        )
    if lecture not in quiz_lectures():
        raise ToolError(
            f"Lecture {lecture} exists, but it has no glossary terms yet, so no quiz can be made. "
            f"Quizzes exist for Lectures {available}. "
            "Retrying with the same number fails again; tell the learner and offer one of those lectures instead."
        )
    return tools.make_quiz(lecture)


def main() -> None:
    parser = argparse.ArgumentParser(description="Glossary MCP server")
    parser.add_argument("--http", action="store_true", help="Start with Streamable HTTP (default: stdio)")
    args = parser.parse_args()
    if args.http:
        print("Starting the MCP server at http://127.0.0.1:8000/mcp (Ctrl+C to stop)")
        server.run(transport="streamable-http")
    else:
        # With stdio, standard output carries protocol messages, so do not print to it
        server.run()


if __name__ == "__main__":
    main()
