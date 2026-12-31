import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi.testclient import TestClient

from api.controllers.prompts_controller import get_prompts_service
from api.main import app
from api.services.prompts_service import (
    InvalidCursorError,
    InvalidPromptInputError,
    OptionRef,
    PromptDetail,
    PromptNotFoundError,
    PromptPage,
    PromptSummaryData,
    PromptsService,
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
        task_type=None,
        target_model=None,
        strategies=[OptionRef("concise", "Concise")],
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


class _Result:
    def all(self) -> list[Any]:
        return []


class _CapturingSession:
    """Records the statements list_prompts builds; returns no rows."""

    def __init__(self) -> None:
        self.statements: list[Any] = []

    async def scalar(self, stmt: Any) -> int:
        self.statements.append(stmt)
        return 0

    async def execute(self, stmt: Any) -> _Result:
        self.statements.append(stmt)
        return _Result()


def test_list_search_sql() -> None:
    from sqlalchemy.dialects import postgresql

    session = _CapturingSession()
    service = PromptsService(session)  # type: ignore[arg-type]
    asyncio.run(service.list_prompts(q="50%_off", task_type=None, limit=10, cursor=None))
    for stmt in session.statements:
        sql = str(stmt.compile(dialect=postgresql.dialect())).lower()
        assert "prompts.title ilike" in sql
        assert "prompts.id in (select" in sql and "union" in sql
        assert "prompt_versions_2.content ilike" in sql and "prompt_versions_1.instruction ilike" in sql
        assert "prompt_versions_2.n = prompts_1.version_count" in sql
        assert "search_text" not in sql and "draft" not in sql
    params = session.statements[0].compile(dialect=postgresql.dialect()).params
    assert set(params.values()) >= {"%50\\%\\_off%"}


def test_list_task_filter_uses_latest_version() -> None:
    from sqlalchemy.dialects import postgresql

    session = _CapturingSession()
    asyncio.run(PromptsService(session).list_prompts(q=None, task_type="code_review", limit=10, cursor=None))  # type: ignore[arg-type]
    for stmt in session.statements:
        sql = str(stmt.compile(dialect=postgresql.dialect())).lower()
        assert "prompt_versions.task_type =" in sql
        assert "prompt_versions.n = prompts.version_count" in sql
    page_sql = str(session.statements[1].compile(dialect=postgresql.dialect())).lower()
    assert "left outer join prompt_versions" in page_sql and "prompts.task_type" not in page_sql


def test_detail_task_and_model_null_without_versions() -> None:
    body = client(FakeService()).get(f"/prompts/{PID}").json()
    assert body["task_type"] is None and body["target_model"] is None and body["latest_version"] is None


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
    assert svc.calls[0][1] == {"title": None, "strategies": None}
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
    assert c.post("/prompts", json={"strategies": ["a", "a"]}).status_code == 422


def test_create_ignores_task_and_model() -> None:
    svc = FakeService()
    assert client(svc).post("/prompts", json={"task_type": "zz", "target_model": "q"}).status_code == 201
    assert svc.calls[0][1] == {"title": None, "strategies": None}


def test_create_unknown_strategy_422() -> None:
    svc = FakeService(InvalidPromptInputError([("strategies", "Unknown or inactive strategy: zz")]))
    r = client(svc).post("/prompts", json={"strategies": ["zz"]})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "strategies"]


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


def test_patch_ignores_task_and_model() -> None:
    svc = FakeService()
    client(svc).patch(f"/prompts/{PID}", json={"title": "x", "task_type": "zz", "target_model": "q"})
    assert svc.calls[0][1] == {"title": "x"}


def test_patch_422s() -> None:
    c = client(FakeService())
    assert c.patch(f"/prompts/{PID}", json={"title": None}).status_code == 422
    assert c.patch(f"/prompts/{PID}", json={"strategies": ["a", "a"]}).status_code == 422
    r = client(FakeService(InvalidPromptInputError([("strategies", "Unknown or inactive strategy: q")]))).patch(
        f"/prompts/{PID}", json={"strategies": ["q"]}
    )
    assert r.status_code == 422
