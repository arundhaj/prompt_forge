from api.db import get_database_url
from api.models import Base


def test_metadata_has_expected_tables():
    assert set(Base.metadata.tables) == {
        "task_types", "target_models", "strategies", "prompts", "prompt_strategies",
        "prompt_versions", "context_files", "context_file_blobs",
    }


def test_database_url_is_normalised(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u@localhost:5432/db")
    assert get_database_url() == "postgresql+psycopg://u@localhost:5432/db"
