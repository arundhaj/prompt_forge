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
from api.services.prompts_service import (
    InvalidPromptInputError,
    OptionMaps,
    OptionRef,
    PromptNotFoundError,
    RefineInProgressError,
    VersionData,
    _Option,
)
from api.services.refine_service import RefineJob, RefineService, VersionConflictError, resolve_settings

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
        self.settings: tuple[str | None, str | None] | None = None

    async def begin(self, prompt_id, instruction, base_version, task_type=None, target_model=None) -> RefineJob:
        self.events.append(f"begin:{base_version}")
        self.settings = (task_type, target_model)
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
        instruction="Write a code review prompt",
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


def test_first_refine_creates_version_from_instruction(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, " Better one ")
    store = FakeStore(make_job())

    response = post(use(store), instruction="  Write a code review prompt ", base_version=0)

    assert response.status_code == 201
    assert response.headers["Location"] == f"/prompts/{PID}/versions/2"
    body = response.json()
    assert body["n"] == 2 and body["source"] == "refined" and body["content"] == "Better one"
    assert body["task_type"] == {"code": "code_review", "label": "Code Review"}
    assert store.events == ["begin:0", "complete"]
    assert store.written == ("Better one", "gemini-test")
    text = requests[0].contents[0].parts[0].text
    assert "<task_type>Code Review</task_type>" in text
    assert "<target_model>Gemini</target_model>" in text
    assert "Concise" in text and 'name="notes.md"' in text and "file text" in text
    assert "<user_instructions>\nWrite a code review prompt\n</user_instructions>" in text
    assert "<draft_prompt>" not in text and "<current_prompt>" not in text


def test_refine_revision_sends_current_content(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Old version")

    response = post(use(FakeStore(job)), instruction="  Tighten it ")

    assert response.status_code == 201
    assert response.json()["source"] == "rerefined"
    text = requests[0].contents[0].parts[0].text
    assert "<current_prompt>\nOld version\n</current_prompt>" in text
    assert "<instruction>\nTighten it\n</instruction>" in text
    assert "<user_instructions>" not in text


def test_refine_revision_with_current_prompt_overrides_stored(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Stored latest")

    response = post(use(FakeStore(job)), instruction="Tighten it", current_prompt="  Edited by user \n")

    assert response.status_code == 201
    text = requests[0].contents[0].parts[0].text
    assert "<current_prompt>\nEdited by user\n</current_prompt>" in text
    assert "Stored latest" not in text


def test_refine_revision_blank_current_prompt_uses_stored(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Tighter")
    job = make_job(source="rerefined", instruction="Tighten it", current_content="Stored latest")

    response = post(use(FakeStore(job)), instruction="Tighten it", current_prompt="   ")

    assert response.status_code == 201
    assert "<current_prompt>\nStored latest\n</current_prompt>" in requests[0].contents[0].parts[0].text


def test_first_refine_ignores_current_prompt(monkeypatch: pytest.MonkeyPatch) -> None:
    requests = fake_model(monkeypatch, "Better")

    response = post(use(FakeStore(make_job())), instruction="Do it", current_prompt="Should be ignored")

    assert response.status_code == 201
    text = requests[0].contents[0].parts[0].text
    assert "<user_instructions>" in text
    assert "Should be ignored" not in text and "<current_prompt>" not in text


def test_refine_rejects_too_long_current_prompt() -> None:
    response = post(use(FakeStore(make_job())), instruction="Do it", current_prompt="x" * 100_001)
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
    response = post(use(store), instruction="Do it")
    assert response.status_code == status
    assert response.json() == {"detail": detail}
    assert store.events == ["begin:None"]  # no lease was taken, so none to release


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"instruction": None},
        {"instruction": "   "},
        {"instruction": ""},
        {"instruction": "x" * 10_001},
        {"instruction": "Do it", "base_version": -1},
    ],
)
def test_refine_rejects_invalid_body(body: dict[str, Any]) -> None:
    store = FakeStore(make_job())
    assert post(use(store), **body).status_code == 422
    assert store.events == []


def test_refine_invalid_uuid() -> None:
    client = use(FakeStore(make_job()))
    assert client.post("/prompts/not-a-uuid/refine", json={"instruction": "Do it"}).status_code == 422


def test_refine_without_api_key_releases_lease(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY")
    store = FakeStore(make_job())

    response = post(use(store), instruction="Do it")

    assert response.status_code == 503
    assert "GOOGLE_API_KEY" in response.json()["detail"]
    assert store.events == ["begin:None", "release"]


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

    response = post(use(store), instruction="Do it")

    assert response.status_code == 502
    assert store.events == ["begin:None", "release"]
    assert store.written is None


def test_refine_model_error_releases_lease(monkeypatch: pytest.MonkeyPatch) -> None:
    async def generate(self, llm_request, stream=False):
        raise RuntimeError("internal detail test-key")
        yield

    monkeypatch.setattr(Gemini, "generate_content_async", generate)
    store = FakeStore(make_job())

    response = post(use(store), instruction="Do it")

    assert response.status_code == 502
    assert response.json() == {"detail": "Prompt refinement failed while calling the model."}
    assert store.events == ["begin:None", "release"]


def test_get_prompt_refiner_is_overridable(monkeypatch: pytest.MonkeyPatch) -> None:
    class StubRefiner:
        model_name = "stub"

        async def refine(self, **kwargs: Any) -> str:
            return "From stub"

    app.dependency_overrides[get_prompt_refiner] = lambda: StubRefiner()
    # Stop at the store: the real service needs the refiner dependency only.
    store = FakeStore(make_job())
    app.dependency_overrides[get_refine_service] = lambda: RefineService(store, StubRefiner())  # type: ignore[arg-type]

    response = post(TestClient(app), instruction="Do it")

    assert response.status_code == 201
    assert response.json()["content"] == "From stub"


def test_refine_passes_task_and_model_to_store(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_model(monkeypatch, "Better")
    store = FakeStore(make_job())
    r = post(use(store), instruction="x", task_type="summarise", target_model="claude")
    assert r.status_code == 201
    assert store.settings == ("summarise", "claude")
    store = FakeStore(make_job())
    post(use(store), instruction="x", task_type=None)
    assert store.settings == (None, None)


def test_refine_invalid_codes_422() -> None:
    errors = [("task_type", "Unknown or inactive task type: zz"), ("target_model", "Unknown or inactive target model: q")]
    store = FakeStore(InvalidPromptInputError(errors))
    r = post(use(store), instruction="x", task_type="zz", target_model="q")
    assert r.status_code == 422
    assert [e["loc"] for e in r.json()["detail"]] == [["body", "task_type"], ["body", "target_model"]]
    assert store.events == ["begin:None"]


def _maps() -> OptionMaps:
    def opts(*rows: tuple[str, bool, bool]) -> dict[str, _Option]:
        return {c: _Option(c.title(), i, active, default) for i, (c, active, default) in enumerate(rows)}

    return OptionMaps(
        task_types=opts(("a", True, True), ("b", True, False), ("old", False, False)),
        target_models=opts(("m1", True, True), ("m2", True, False)),
    )


def test_resolve_settings_precedence() -> None:
    maps = _maps()
    assert resolve_settings(maps, "b", "m2", "a", "m1") == ("b", "m2")  # request wins
    assert resolve_settings(maps, None, None, "b", "m2") == ("b", "m2")  # then the latest version
    assert resolve_settings(maps, None, None, None, None) == ("a", "m1")  # then the default
    assert resolve_settings(maps, None, None, "old", "m2") == ("a", "m2")  # a retired latest value is skipped


def test_resolve_settings_errors() -> None:
    maps = _maps()
    with pytest.raises(InvalidPromptInputError) as exc:
        resolve_settings(maps, "old", "nope", None, None)
    assert [f for f, _ in exc.value.errors] == ["task_type", "target_model"]
    maps.task_types["a"] = _Option("A", 0, True, False)  # no default configured
    with pytest.raises(InvalidPromptInputError) as exc:
        resolve_settings(maps, None, None, None, None)
    assert [f for f, _ in exc.value.errors] == ["task_type"]
