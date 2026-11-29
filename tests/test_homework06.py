"""Lecture 06 homework tests (no LLM or API key used).

The glossary MCP server is started for real over stdio; only the model is replaced.
Basic: get_lecture_summary is published without touching the agent side.
Implementation: make_quiz is published, and out-of-range lectures come back as
tool execution errors (isError: true) that the model can read.
"""

import json

import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.messages import ModelResponse, RetryPromptPart, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import FunctionModel
from pydantic_ai.models.test import TestModel

from app import mcp_server
from app.mcp_agent import MCP_CONFIG, build_mcp_agent

SUMMARY = "glossary_get_lecture_summary"
QUIZ = "glossary_make_quiz"


@pytest.fixture
def config(tmp_path):
    spec = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))["mcpServers"]["glossary"]
    path = tmp_path / "mcp_servers.json"
    path.write_text(json.dumps({"mcpServers": {"glossary": spec}}), encoding="utf-8")
    return path


def _parts(result, kind):
    return [p for m in result.all_messages() for p in m.parts if isinstance(p, kind)]


def _calls(*calls):
    """Scripted model: make the given tool calls in order, then answer."""

    def fn(messages, info):
        made = sum(isinstance(p, ToolCallPart) for m in messages for p in m.parts)
        if made < len(calls):
            name, args = calls[made]
            return ModelResponse(parts=[ToolCallPart(name, args)])
        return ModelResponse(parts=[TextPart("done")])

    return FunctionModel(fn)


# --- Basic ---------------------------------------------------------------


def test_summary_tool_is_published(config):
    model = TestModel(call_tools=[])
    build_mcp_agent(config).run_sync("Tool list", model=model)
    offered = {t.name for t in model.last_model_request_parameters.function_tools}
    assert {"glossary_search_glossary", SUMMARY} <= offered


def test_summary_for_lecture_2_comes_back_through_mcp(config):
    result = build_mcp_agent(config).run_sync(
        "What do we learn in Lecture 2?", model=_calls((SUMMARY, {"lecture": 2}))
    )
    returns = _parts(result, ToolReturnPart)
    assert [r.tool_name for r in returns] == [SUMMARY]
    assert "Lecture 02" in str(returns[0].content) or "02" in str(returns[0].content)


# --- Implementation ------------------------------------------------------


def test_quiz_tool_is_published_with_lecture_03_description(config):
    model = TestModel(call_tools=[])
    build_mcp_agent(config).run_sync("Tool list", model=model)
    quiz = next(t for t in model.last_model_request_parameters.function_tools if t.name == QUIZ)
    assert "review question" in quiz.description
    assert quiz.parameters_json_schema["properties"]["lecture"]["type"] == "integer"


def test_quiz_in_range_returns_question(config):
    result = build_mcp_agent(config).run_sync("Quiz me", model=_calls((QUIZ, {"lecture": 2})))
    quiz = json.loads(str(_parts(result, ToolReturnPart)[0].content))
    assert quiz["lecture"] == 2 and quiz["question"] and quiz["answer"]


@pytest.mark.parametrize(
    ("lecture", "expected"),
    [(99, "out of range: AIE2026 has Lectures 1-13"), (0, "out of range"), (-1, "out of range"), (5, "no glossary terms yet")],
)
def test_out_of_range_reaches_model_as_readable_error(config, lecture, expected):
    result = build_mcp_agent(config).run_sync("Quiz me", model=_calls((QUIZ, {"lecture": lecture})))
    assert not _parts(result, ToolReturnPart)  # Not disguised as a successful result
    retry = _parts(result, RetryPromptPart)
    assert len(retry) == 1 and retry[0].tool_name == QUIZ
    text = retry[0].model_response()
    assert expected in text
    assert "Quizzes exist for Lectures 1, 2, 3, 4, 6" in text  # Tells the model what would work


def test_model_can_recover_after_error(config):
    result = build_mcp_agent(config).run_sync(
        "Quiz me", model=_calls((QUIZ, {"lecture": 99}), (QUIZ, {"lecture": 3}))
    )
    assert json.loads(str(_parts(result, ToolReturnPart)[0].content))["lecture"] == 3


def test_repeating_the_same_bad_call_exhausts_retries(config):
    with pytest.raises(UnexpectedModelBehavior, match="exceeded max retries"):
        build_mcp_agent(config).run_sync("Quiz me", model=_calls((QUIZ, {"lecture": 99}), (QUIZ, {"lecture": 99})))


def test_quiz_lectures_follow_the_glossary():
    assert mcp_server.quiz_lectures() == [1, 2, 3, 4, 6]
