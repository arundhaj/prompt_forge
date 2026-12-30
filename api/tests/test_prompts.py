import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi.testclient import TestClient

from api.controllers.prompts_controller import get_prompts_service
from api.main import app
from api.services.prompts_service import (
    DraftFixedError,
    InvalidCursorError,
    InvalidPromptInputError,
    OptionRef,
    PromptDetail,
    PromptNotFoundError,
    PromptPage,
    PromptSummaryData,
    RefineInProgressError,
    build_search_text,
    decode_cursor,
    encode_cursor,
    escape_like,
)

NOW = datetime(2026, 1, 2, 3, 4, 5, 123456, tzinfo=UTC)
PID = uuid.uuid4()


def make_detail(**kw: Any) -> PromptDetail:
    base: dict[str, Any] = dict(
        id=PID,
        title="T",
        task_type=OptionRef("code_review", "Code Review"),
        target_model=OptionRef("gemini", "Gemini"),
        strategies=[OptionRef("concise", "Concise")],
        draft="",
        files=[],
        latest_version=None,
        version_count=0,
        created_at=NOW,
        updated_at=NOW,
    )
    base.update(kw)
    return PromptDetail(**base)


class FakeService:
    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.calls: list[tuple[str, Any]] = []

    def _go(self, name: str, arg: Any) -> None:
        self.calls.append((name, arg))
        if self.exc:
            raise self.exc

    async def list_prompts(self, **kw: Any) -> PromptPage:
        self._go("list", kw)
        item = PromptSummaryData(PID, "T", OptionRef("a", "A"), OptionRef("b", "B"), 0, "snip", NOW)
        return PromptPage([item], 1, "next")

    async def create_prompt(self, **kw: Any) -> PromptDetail:
        self._go("create", kw)
        return make_detail()

    async def get_prompt(self, prompt_id: uuid.UUID) -> PromptDetail:
        self._go("get", prompt_id)
        return make_detail()

    async def update_prompt(self, prompt_id: uuid.UUID, changes: dict[str, Any]) -> PromptDetail:
        self._go("update", changes)
        return make_detail(title=changes.get("title", "T"))


def client(service: FakeService) -> TestClient:
    app.dependency_overrides[get_prompts_service] = lambda: service
    return TestClient(app)


def teardown_function() -> None:
    app.dependency_overrides.clear()


# helpers


def test_cursor_round_trip() -> None:
    assert decode_cursor(encode_cursor(NOW, PID)) == (NOW, PID)


def test_cursor_garbage_rejected() -> None:
    for bad in ("!!!", "bm90YWN1cnNvcg", encode_cursor(NOW, PID)[:-6]):
        try:
            decode_cursor(bad)
        except InvalidCursorError:
            continue
        raise AssertionError(bad)


def test_escape_like() -> None:
    assert escape_like(r"50%_off\x") == r"50\%\_off\\x"


def test_build_search_text() -> None:
    assert build_search_text("My Title", "Code Review", "Gemini", "Draft", "Body") == (
        "my title\ncode review\ngemini\ndraft\nbody"
    )
    assert build_search_text("a", "b", "c", "", None).endswith("\n\n")


# list


def test_list_defaults_and_shape() -> None:
    svc = FakeService()
    r = client(svc).get("/prompts")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["next_cursor"] == "next"
    assert body["items"][0]["task_type"] == {"code": "a", "label": "A"}
    assert svc.calls[0][1] == {"q": None, "task_type": None, "limit": 50, "cursor": None}


def test_list_parameters_and_cursor() -> None:
    svc = FakeService()
    cursor = encode_cursor(NOW, PID)
    r = client(svc).get("/prompts", params={"q": "x", "task_type": "t", "limit": 100, "cursor": cursor})
    assert r.status_code == 200
    assert svc.calls[0][1] == {"q": "x", "task_type": "t", "limit": 100, "cursor": (NOW, PID)}


def test_list_422s() -> None:
    c = client(FakeService())
    assert c.get("/prompts", params={"sort": "title"}).status_code == 422
    assert c.get("/prompts", params={"limit": 101}).status_code == 422
    assert c.get("/prompts", params={"limit": 0}).status_code == 422
    assert c.get("/prompts", params={"cursor": "garbage"}).status_code == 422


# create


def test_create_with_defaults() -> None:
    svc = FakeService()
    r = client(svc).post("/prompts", json={})
    assert r.status_code == 201
    assert r.headers["location"] == f"/prompts/{PID}"
    assert svc.calls[0][1] == {
        "title": None, "task_type": None, "target_model": None, "strategies": None, "draft": None,
    }
    assert r.json()["latest_version"] is None


def test_create_blank_title_and_trim() -> None:
    svc = FakeService()
    c = client(svc)
    c.post("/prompts", json={"title": "   "})
    c.post("/prompts", json={"title": "  hi  "})
    assert svc.calls[0][1]["title"] == "Untitled prompt"
    assert svc.calls[1][1]["title"] == "hi"


def test_create_422s() -> None:
    c = client(FakeService())
    assert c.post("/prompts", json={"title": "x" * 81}).status_code == 422
    assert c.post("/prompts", json={"title": " " + "x" * 80 + " "}).status_code == 201
    assert c.post("/prompts", json={"draft": "x" * 10_001}).status_code == 422
    assert c.post("/prompts", json={"strategies": ["a", "a"]}).status_code == 422


def test_create_unknown_code_422() -> None:
    svc = FakeService(InvalidPromptInputError([("task_type", "Unknown or inactive task type: zz")]))
    r = client(svc).post("/prompts", json={"task_type": "zz"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "task_type"]


# get


def test_get_and_404() -> None:
    assert client(FakeService()).get(f"/prompts/{PID}").status_code == 200
    r = client(FakeService(PromptNotFoundError())).get(f"/prompts/{PID}")
    assert r.status_code == 404 and r.json() == {"detail": "Prompt not found"}
    assert client(FakeService()).get("/prompts/nope").status_code == 422


# patch


def test_patch_passes_only_set_fields() -> None:
    svc = FakeService()
    r = client(svc).patch(f"/prompts/{PID}", json={"title": "New", "strategies": []})
    assert r.status_code == 200 and r.json()["title"] == "New"
    assert svc.calls[0][1] == {"title": "New", "strategies": []}


def test_patch_blank_title() -> None:
    svc = FakeService()
    client(svc).patch(f"/prompts/{PID}", json={"title": "  "})
    assert svc.calls[0][1] == {"title": "Untitled prompt"}


def test_patch_404() -> None:
    assert client(FakeService(PromptNotFoundError())).patch(f"/prompts/{PID}", json={}).status_code == 404


def test_patch_draft_fixed_409() -> None:
    r = client(FakeService(DraftFixedError())).patch(f"/prompts/{PID}", json={"draft": "x"})
    assert r.status_code == 409
    assert r.json() == {"detail": "The draft is fixed after the first version"}


def test_patch_refine_active_409() -> None:
    r = client(FakeService(RefineInProgressError())).patch(f"/prompts/{PID}", json={"draft": "x"})
    assert r.status_code == 409


def test_patch_422s() -> None:
    c = client(FakeService())
    assert c.patch(f"/prompts/{PID}", json={"title": None}).status_code == 422
    assert c.patch(f"/prompts/{PID}", json={"draft": "x" * 10_001}).status_code == 422
    assert c.patch(f"/prompts/{PID}", json={"strategies": ["a", "a"]}).status_code == 422
    r = client(FakeService(InvalidPromptInputError([("strategies", "Unknown or inactive strategy: q")]))).patch(
        f"/prompts/{PID}", json={"strategies": ["q"]}
    )
    assert r.status_code == 422
