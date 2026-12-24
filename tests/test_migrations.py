from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect


def test_initial_schema(database: Config, tmp_path: Path) -> None:
    assert ScriptDirectory.from_config(database).get_heads() == ["0001"]
    command.check(database)
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    try:
        schema = inspect(engine)
        columns = schema.get_columns("predictions")
        assert {column["name"] for column in columns} == {
            "id",
            "created_at",
            "title",
            "text",
            "category",
            "prediction",
            "probability",
        }
        indexes = schema.get_indexes("predictions")
        assert any(index["column_names"] == ["category", "id"] for index in indexes)
    finally:
        engine.dispose()
