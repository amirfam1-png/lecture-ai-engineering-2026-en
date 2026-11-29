"""Lecture 06 homework (Implementation): how an out-of-range make_quiz call reaches the model.

    uv run python -m scripts.hw06_error_paths

No API key needed. The real glossary MCP server is started over stdio from
app/mcp_servers.json; only the model is replaced by a scripted FunctionModel,
so every run is reproducible. For each scenario we print what the server sent
and the exact text the next model request contained.

Scenarios
  A  make_quiz(2)                       normal result
  B  make_quiz(99)  then recover         isError result -> RetryPromptPart, model replies
  C  make_quiz(5)   then recover         lecture exists, no glossary terms
  D  make_quiz(99)  twice in a row       retry budget (agent default: 1 retry per tool)
  E  plain-text "not found" (Lecture 03) for comparison: arrives as a normal success
"""

import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")

from pydantic_ai import Agent  # noqa: E402
from pydantic_ai.exceptions import UnexpectedModelBehavior  # noqa: E402
from pydantic_ai.messages import (  # noqa: E402
    ModelRequest,
    ModelResponse,
    RetryPromptPart,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
)
from pydantic_ai.models.function import FunctionModel  # noqa: E402

from app import tools  # noqa: E402
from app.mcp_agent import INSTRUCTIONS, MCP_CONFIG, build_mcp_agent  # noqa: E402

QUIZ = "glossary_make_quiz"


def glossary_only_config() -> Path:
    """Start only the glossary server, as the tests do."""
    spec = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))["mcpServers"]["glossary"]
    path = Path(tempfile.mkdtemp()) / "mcp_servers.json"
    path.write_text(json.dumps({"mcpServers": {"glossary": spec}}), encoding="utf-8")
    return path


def scripted(calls: list[int]) -> FunctionModel:
    """Call make_quiz with each lecture in turn, then answer with text."""

    def fn(messages, info):
        made = sum(isinstance(p, ToolCallPart) for m in messages for p in m.parts)
        if made < len(calls):
            return ModelResponse(parts=[ToolCallPart(QUIZ, {"lecture": calls[made]})])
        return ModelResponse(parts=[TextPart("(scripted final answer)")])

    return FunctionModel(fn)


def show(result_or_messages) -> None:
    messages = result_or_messages.all_messages() if hasattr(result_or_messages, "all_messages") else result_or_messages
    for message in messages:
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                print(f"  [tool call]   {part.tool_name}({json.dumps(part.args_as_dict())})")
            elif isinstance(part, ToolReturnPart):
                print(f"  [tool return] {part.tool_name} -> {str(part.content)[:160]}")
            elif isinstance(part, RetryPromptPart):
                print(f"  [tool error]  {part.tool_name}")
                print("  text the model receives next:")
                for line in part.model_response().splitlines():
                    print(f"    | {line}")


def run(label: str, calls: list[int]) -> None:
    print(f"\n=== {label} ===")
    agent = build_mcp_agent(glossary_only_config())
    try:
        result = agent.run_sync("Make a quiz", model=scripted(calls))
        show(result)
        print(f"  [final] {result.output}")
    except UnexpectedModelBehavior as e:
        print(f"  [run aborted] {type(e).__name__}: {e}")
        if e.__cause__:
            print(f"  [cause]       {type(e.__cause__).__name__}: {e.__cause__}")


def plain_text_comparison() -> None:
    print("\n=== E: Lecture 03 behaviour (plain-text reply, no isError) ===")
    agent = Agent(instructions=INSTRUCTIONS)
    agent.tool_plain(tools.make_quiz)

    def fn(messages, info):
        if not any(isinstance(p, ToolReturnPart) for m in messages for p in m.parts):
            return ModelResponse(parts=[ToolCallPart("make_quiz", {"lecture": 99})])
        return ModelResponse(parts=[TextPart("(scripted final answer)")])

    show(agent.run_sync("Make a quiz", model=FunctionModel(fn)))


if __name__ == "__main__":
    run("A: make_quiz(2), in range", [2])
    run("B: make_quiz(99), out of course range, then the model answers", [99])
    run("C: make_quiz(5), real lecture without glossary terms, then the model answers", [5])
    run("D: make_quiz(99) twice (model ignores the message)", [99, 99])
    run("E-check: make_quiz(99) then corrected make_quiz(3)", [99, 3])
    plain_text_comparison()
