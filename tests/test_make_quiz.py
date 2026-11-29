"""第6回 宿題（実装）: MCP サーバーの make_quiz のテスト（LLM も API キーも使わない）。"""

import json

import pytest
from mcp.server.mcpserver.exceptions import ToolError
from pydantic_ai.messages import ToolReturnPart
from pydantic_ai.models.test import TestModel

from app import mcp_server
from app.mcp_agent import build_mcp_agent


def test_make_quiz_returns_question_and_answer():
    quiz = json.loads(mcp_server.make_quiz(2))
    assert quiz["lecture"] == 2
    assert quiz["question"].endswith("の意味は？") and quiz["answer"]


@pytest.mark.parametrize("lecture", [0, -1, 14, 99])
def test_out_of_range_lecture_returns_message(lecture):
    assert "この講座は第1回〜第13回" in mcp_server.make_quiz(lecture)


def test_lecture_without_terms_lists_available_lectures():
    message = mcp_server.make_quiz(5)  # 第5回の用語は用語集にない
    assert "まだ用語集にありません" in message and "第2回" in message


def test_error_modes_raise(monkeypatch):
    monkeypatch.setattr(mcp_server, "ERROR_MODE", "value_error")
    with pytest.raises(ValueError):
        mcp_server.make_quiz(99)
    monkeypatch.setattr(mcp_server, "ERROR_MODE", "tool_error")
    with pytest.raises(ToolError):
        mcp_server.make_quiz(99)


def test_make_quiz_is_published_and_returns_through_mcp():
    model = TestModel(call_tools=["glossary_make_quiz"])
    result = build_mcp_agent().run_sync("クイズを出して", model=model)
    offered = {t.name for t in model.last_model_request_parameters.function_tools}
    assert "glossary_make_quiz" in offered
    returns = [p for m in result.all_messages() for p in m.parts if isinstance(p, ToolReturnPart)]
    assert returns and returns[0].tool_name == "glossary_make_quiz"
