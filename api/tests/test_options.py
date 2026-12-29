from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from api.controllers.options_controller import get_options_service
from api.db import MissingDatabaseUrlError, get_session
from api.main import app
from api.services.options_service import Option, Options


class FakeService:
    async def get_options(self) -> Options:
        return Options(
            task_types=[Option("code_review", "Code Review", True), Option("other", "Other")],
            target_models=[Option("gemini", "Gemini 3.5 Flash", True, "google")],
            strategies=[
                Option("cot", "Chain-of-Thought", True),
                Option("few", "Few-shot"),
                Option("xml", "XML tags", True),
            ],
        )


class BrokenService:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    async def get_options(self) -> Options:
        raise self.exc


def _client(service) -> TestClient:
    app.dependency_overrides[get_options_service] = lambda: service
    return TestClient(app)


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_options_shape_and_defaults() -> None:
    body = _client(FakeService()).get("/options").json()

    assert body["task_types"][0] == {"code": "code_review", "label": "Code Review"}
    assert body["target_models"] == [
        {"code": "gemini", "label": "Gemini 3.5 Flash", "provider": "google"}
    ]
    assert body["defaults"] == {
        "task_type": "code_review",
        "target_model": "gemini",
        "strategies": ["cot", "xml"],
    }
    assert body["limits"]["max_draft_chars"] == 10_000
    assert body["limits"]["max_file_bytes"] == 1_048_576
    assert ".pdf" in body["limits"]["file_extensions"]


def test_options_database_error_is_503_without_leaking() -> None:
    exc = OperationalError("SELECT 1", {}, Exception("password=secret host=db"))
    response = _client(BrokenService(exc)).get("/options")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is unavailable"}


def test_options_missing_database_url_is_503(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    app.dependency_overrides.clear()
    response = TestClient(app).get("/options")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database is not configured"}


def test_other_routes_work_without_database(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert TestClient(app).get("/hello").status_code == 200
