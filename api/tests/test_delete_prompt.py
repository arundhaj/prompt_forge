import uuid

from fastapi.testclient import TestClient

from api.controllers.prompts_controller import get_prompts_service
from api.main import app
from api.services.prompts_service import PromptNotFoundError, RefineInProgressError


class FakeService:
    def __init__(self, exc: Exception | None = None) -> None:
        self.exc = exc
        self.deleted: list[uuid.UUID] = []

    async def delete_prompt(self, prompt_id: uuid.UUID) -> None:
        if self.exc:
            raise self.exc
        self.deleted.append(prompt_id)


def _client(service: FakeService) -> TestClient:
    app.dependency_overrides[get_prompts_service] = lambda: service
    return TestClient(app)


def teardown_function() -> None:
    app.dependency_overrides.clear()


def test_delete_returns_204() -> None:
    service = FakeService()
    pid = uuid.uuid4()
    response = _client(service).delete(f"/prompts/{pid}")
    assert response.status_code == 204
    assert response.content == b""
    assert service.deleted == [pid]


def test_delete_missing_returns_404() -> None:
    response = _client(FakeService(PromptNotFoundError())).delete(f"/prompts/{uuid.uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Prompt not found"}


def test_delete_during_refine_returns_409() -> None:
    response = _client(FakeService(RefineInProgressError())).delete(f"/prompts/{uuid.uuid4()}")
    assert response.status_code == 409
    assert response.json() == {"detail": "A refinement is in progress for this prompt"}


def test_delete_invalid_uuid_returns_422() -> None:
    assert _client(FakeService()).delete("/prompts/not-a-uuid").status_code == 422
