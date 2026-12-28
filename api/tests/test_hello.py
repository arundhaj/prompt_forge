from fastapi.testclient import TestClient

from api.main import app
from api.services.hello_service import HelloService

client = TestClient(app)


def test_get_hello() -> None:
    response = client.get("/hello")

    assert response.status_code == 200
    assert response.json() == {"message": "Hello, World!"}


def test_hello_service_returns_greeting() -> None:
    assert HelloService().get_greeting() == "Hello, World!"
