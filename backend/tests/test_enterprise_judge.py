import json

from pydantic import BaseModel

from app.eval.enterprise_judge import EnterpriseJudgeLLM
from app.eval.metrics import build_metrics


class DummySchema(BaseModel):
    answer: str


class FakeResponse:
    def __init__(self, content: str):
        self.choices = [type("Choice", (), {"message": type("Message", (), {"content": content})()})()]


class FakeCompletions:
    def __init__(self, content: str):
        self.content = content
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return FakeResponse(self.content)


class FakeChat:
    def __init__(self, content: str):
        self.completions = FakeCompletions(content)


class FakeClient:
    def __init__(self, content: str):
        self.chat = FakeChat(content)


def test_enterprise_judge_returns_string_without_schema():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")
    judge.model = FakeClient("plain text")

    assert judge.generate("hello") == "plain text"


def test_enterprise_judge_coerces_schema_response():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")
    judge.model = FakeClient(json.dumps({"answer": "ok"}))

    result = judge.generate("hello", schema=DummySchema)

    assert result.answer == "ok"


def test_build_metrics_uses_judge_object():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")

    metrics = build_metrics(["answer_relevancy", "g_eval:coherence"], judge)

    assert metrics[0].model is judge
    assert metrics[1].model is judge


def test_enterprise_judge_extracts_json_from_wrapped_content():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")
    judge.model = FakeClient("Here is the result: {\"answer\": \"ok\"}")

    result = judge.generate("hello", schema=DummySchema)

    assert result.answer == "ok"


def test_enterprise_judge_extracts_json_from_json_prefix_content():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")
    judge.model = FakeClient("JSON: {\"answer\": \"ok\"}")

    result = judge.generate("hello", schema=DummySchema)

    assert result.answer == "ok"


def test_enterprise_judge_extracts_json_from_markdown_fence_content():
    judge = EnterpriseJudgeLLM(base_url="https://example.com/v1", model_name="deepseek-v4-pro", api_key="secret")
    judge.model = FakeClient("```json\n{\"answer\": \"ok\"}\n```")

    result = judge.generate("hello", schema=DummySchema)

    assert result.answer == "ok"
