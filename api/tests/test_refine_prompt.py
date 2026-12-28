"""No test here makes a network call or needs a real key."""

from collections.abc import AsyncGenerator

import pytest
from fastapi.testclient import TestClient
from google.adk.models.google_llm import Gemini
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from api.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")


def fake_model(
    monkeypatch: pytest.MonkeyPatch,
    text: str,
    finish_reason: types.FinishReason = types.FinishReason.STOP,
) -> list[LlmRequest]:
    """Replace the Gemini call so the real ADK agent and runner still execute."""
    requests: list[LlmRequest] = []

    async def generate(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        requests.append(llm_request)
        yield LlmResponse(
            content=types.Content(role="model", parts=[types.Part(text=text)]),
            finish_reason=finish_reason,
        )

    monkeypatch.setattr(Gemini, "generate_content_async", generate)
    return requests


def test_refine_prompt_success(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, " Better one ")

    for _ in range(2):
        response = client.post("/refine_prompt", json={"text": "  a {draft}  "})
        assert response.status_code == 200
        assert response.json() == {"refined_prompt": "Better one"}

    # Each request has a fresh session, so no earlier turns are carried over.
    assert [len(r.contents) for r in requests] == [1, 1]
    assert requests[0].contents[0].parts[0].text == (
        "<draft_prompt>\na {draft}\n</draft_prompt>"
    )


@pytest.mark.parametrize("text", ["", "   \n\t ", "x" * 10_001])
def test_refine_prompt_rejects_invalid_text(text: str) -> None:
    assert client.post("/refine_prompt", json={"text": text}).status_code == 422


def test_refine_prompt_without_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY")

    response = client.post("/refine_prompt", json={"text": "draft"})

    assert response.status_code == 503
    assert "GOOGLE_API_KEY" in response.json()["detail"]


@pytest.mark.parametrize(
    ("text", "finish_reason"),
    [("partial", types.FinishReason.MAX_TOKENS), ("  ", types.FinishReason.STOP)],
)
def test_refine_prompt_unusable_reply(
    monkeypatch: pytest.MonkeyPatch,
    text: str,
    finish_reason: types.FinishReason,
) -> None:
    fake_model(monkeypatch, text, finish_reason)

    response = client.post("/refine_prompt", json={"text": "draft"})

    assert response.status_code == 502


def test_refine_prompt_model_error(monkeypatch: pytest.MonkeyPatch) -> None:
    async def generate(self, llm_request, stream=False):
        raise RuntimeError("internal detail test-key")
        yield

    monkeypatch.setattr(Gemini, "generate_content_async", generate)

    response = client.post("/refine_prompt", json={"text": "draft"})

    assert response.status_code == 502
    assert response.json() == {
        "detail": "Prompt refinement failed while calling the model."
    }
