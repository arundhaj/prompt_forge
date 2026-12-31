"""No test here makes a network call, needs a real key or a database."""

import uuid
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from google.adk.models.google_llm import Gemini
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from api.controllers.refine_controller import get_prompt_refiner, get_refine_service
from api.llm.prompt_refiner import PromptRefiner
from api.main import app
from api.services.prompts_service import OptionRef, PromptNotFoundError, RefineInProgressError, VersionData
from api.services.refine_service import (
    EmptyDraftError,
    NothingToRefineError,
    RefineJob,
    RefineService,
    VersionConflictError,
)

PID = uuid.uuid4()
NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)


@pytest.fixture(autouse=True)
def api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")


def teardown_function() -> None:
    app.dependency_overrides.clear()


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


class FakeStore:
    """In-memory stand-in for SqlRefineStore that records lease handling."""

    def __init__(self, job: RefineJob | Exception) -> None:
        self.job = job
        self.events: list[str] = []
        self.written: tuple[str, str] | None = None

    async def begin(self, prompt_id, mode, instruction, base_version) -> RefineJob:
        self.events.append(f"begin:{mode}:{base_version}")
        if isinstance(self.job, Exception):
            raise self.job
        return self.job

    async def complete(self, job: RefineJob, content: str, refined_with: str) -> VersionData:
        self.events.append("complete")
        self.written = (content, refined_with)
        return VersionData(
            n=2,
            source=job.source,
            summary=job.summary,
            task_type=OptionRef(job.task_type, job.task_label),
            target_model=OptionRef(job.target_model, job.model_label),
            strategies=[OptionRef("concise", "Concise")],
            restored_from=None,
            char_count=len(content),
            created_at=NOW,
            content=content,
        )

    async def release(self, job: RefineJob) -> None:
        self.events.append("release")


def make_job(**kw: Any) -> RefineJob:
    base: dict[str, Any] = dict(
        prompt_id=PID,
        token=uuid.uuid4(),
        source="refined",
        summary="Refined for Gemini (Code Review)",
        instruction=None,
        draft="a {draft}",
        current_content=None,
        task_type="code_review",
        target_model="gemini",
        strategies=["concise"],
        task_label="Code Review",
        model_label="Gemini",
        strategy_labels=["Concise"],
        context_files=[("notes.md", "file text")],
    )
    return RefineJob(**{**base, **kw})


def use(store: FakeStore) -> TestClient:
    app.dependency_overrides[get_refine_service] = lambda: RefineService(store, PromptRefiner("gemini-test"))
    return TestClient(app)


def post(client: TestClient, **body: Any):
    return client.post(f"/prompts/{PID}/refine", json=body)


def test_refine_draft_creates_version(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, " Better one ")
    store = FakeStore(make_job())

    response = post(use(store), mode="draft", base_version=0)

    assert response.status_code == 201
    assert response.headers["Location"] == f"/prompts/{PID}/versions/2"
    body = response.json()
    assert body["n"] == 2 and body["source"] == "refined" and body["content"] == "Better one"
    assert body["task_type"] == {"code": "code_review", "label": "Code Review"}
    assert store.events == ["begin:draft:0", "complete"]
    assert store.written == ("Better one", "gemini-test")
    text = requests[0].contents[0].parts[0].text
    assert "<task_type>Code Review</task_type>" in text
    assert "<target_model>Gemini</target_model>" in text
    assert "Concise" in text and 'name="notes.md"' in text and "file text" in text
    assert "<draft_prompt>\na {draft}\n</draft_prompt>" in text


def test_refine_instruction_sends_current_content(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Old version")

    response = post(use(FakeStore(job)), mode="instruction", instruction="  Tighten it ")

    assert response.status_code == 201
    assert response.json()["source"] == "rerefined"
    text = requests[0].contents[0].parts[0].text
    assert "<current_prompt>\nOld version\n</current_prompt>" in text
    assert "<instruction>\nTighten it\n</instruction>" in text
    assert "<draft_prompt>" not in text


def test_refine_instruction_with_current_prompt_overrides_stored(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Stored latest")

    response = post(
        use(FakeStore(job)), mode="instruction", instruction="Tighten it", current_prompt="  Edited by user \n"
    )

    assert response.status_code == 201
    text = requests[0].contents[0].parts[0].text
    assert "<current_prompt>\nEdited by user\n</current_prompt>" in text
    assert "Stored latest" not in text


def test_refine_instruction_blank_current_prompt_uses_stored(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Stored latest")

    response = post(use(FakeStore(job)), mode="instruction", instruction="Tighten it", current_prompt="   ")

    assert response.status_code == 201
    assert "<current_prompt>\nStored latest\n</current_prompt>" in requests[0].contents[0].parts[0].text


def test_refine_draft_ignores_current_prompt(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Better")

    response = post(use(FakeStore(make_job())), mode="draft", current_prompt="Should be ignored")

    assert response.status_code == 201
    text = requests[0].contents[0].parts[0].text
    assert "<draft_prompt>\na {draft}\n</draft_prompt>" in text
    assert "Should be ignored" not in text and "<current_prompt>" not in text


def test_refine_rejects_too_long_current_prompt() -> None:
    response = post(use(FakeStore(make_job())), mode="draft", current_prompt="x" * 100_001)
    assert response.status_code == 422


@pytest.mark.parametrize(
    ("exc", "status", "detail"),
    [
        (PromptNotFoundError(), 404, "Prompt not found"),
        (RefineInProgressError(), 409, "A refinement is in progress for this prompt"),
        (VersionConflictError(), 409, "base_version is not the latest version of this prompt"),
    ],
)
def test_refine_store_errors(exc: Exception, status: int, detail: str) -> None:
    store = FakeStore(exc)
    response = post(use(store), mode="draft")
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert store.events == ["begin:draft:None"]  # no lease was taken, so none to release


@pytest.mark.parametrize("exc", [EmptyDraftError(), NothingToRefineError()])
def test_refine_unprocessable(exc: Exception) -> None:
    response = post(use(FakeStore(exc)), mode="draft")
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "mode"]


@pytest.mark.parametrize(
    "body",
    [
        {"mode": "nope"},
        {},
        {"mode": "instruction"},
        {"mode": "instruction", "instruction": "   "},
        {"mode": "instruction", "instruction": "x" * 10_001},
        {"mode": "draft", "base_version": -1},
    ],
)
def test_refine_rejects_invalid_body(body: dict[str, Any]) -> None:
    store = FakeStore(make_job())
    assert post(use(store), **body).status_code == 422
    assert store.events == []


def test_refine_invalid_uuid() -> None:
    client = use(FakeStore(make_job()))
    assert client.post("/prompts/not-a-uuid/refine", json={"mode": "draft"}).status_code == 422


def test_refine_without_api_key_releases_lease(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY")
    store = FakeStore(make_job())

    response = post(use(store), mode="draft")

    assert response.status_code == 503
    assert "GOOGLE_API_KEY" in response.json()["detail"]
    assert store.events == ["begin:draft:None", "release"]


@pytest.mark.parametrize(
    ("text", "finish_reason"),
    [
        ("partial", types.FinishReason.MAX_TOKENS),
        ("  ", types.FinishReason.STOP),
        ("x" * 100_001, types.FinishReason.STOP),
    ],
)
def test_refine_unusable_reply_releases_lease(
    monkeypatch: pytest.MonkeyPatch, text: str, finish_reason: types.FinishReason
) -> None:
    fake_model(monkeypatch, text, finish_reason)
    store = FakeStore(make_job())

    response = post(use(store), mode="draft")

    assert response.status_code == 502
    assert store.events == ["begin:draft:None", "release"]
    assert store.written is None


def test_refine_model_error_releases_lease(monkeypatch: pytest.MonkeyPatch) -> None:
    async def generate(self, llm_request, stream=False):
        raise RuntimeError("internal detail test-key")
        yield

    monkeypatch.setattr(Gemini, "generate_content_async", generate)
    store = FakeStore(make_job())

    response = post(use(store), mode="draft")

    assert response.status_code == 502
    assert response.json() == {"detail": "Prompt refinement failed while calling the model."}
    assert store.events == ["begin:draft:None", "release"]


def test_get_prompt_refiner_is_overridable(monkeypatch: pytest.MonkeyPatch) -> None:
    class StubRefiner:
        model_name = "stub"

        async def refine(self, **kwargs: Any) -> str:
            return "From stub"

    app.dependency_overrides[get_prompt_refiner] = lambda: StubRefiner()
    # Stop at the store: the real service needs the refiner dependency only.
    store = FakeStore(make_job())
    app.dependency_overrides[get_refine_service] = lambda: RefineService(store, StubRefiner())  # type: ignore[arg-type]

    response = post(TestClient(app), mode="draft")

    assert response.status_code == 201
    assert response.json()["content"] == "From stub"
