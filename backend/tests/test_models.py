"""Mapper registration regression; live schema checks are in test_database.py."""
from sqlalchemy.orm import configure_mappers
import app.db.models
from app.db.base import Base


def test_all_mappers_configure():
    configure_mappers()
    assert len(Base.metadata.tables) == 36


def test_initial_migration_is_independent_of_live_metadata(monkeypatch):
    import io
    import runpy
    from pathlib import Path
    from sqlalchemy import MetaData
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    revision = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                  "migrations/versions/20261227_0001_initial_schema.py"))

    def render():
        buffer = io.StringIO()
        context = MigrationContext.configure(dialect_name="postgresql", opts={
            "as_sql": True, "output_buffer": buffer,
        })
        with Operations.context(context):
            revision["upgrade"]()
            revision["downgrade"]()
        return buffer.getvalue()

    baseline = render()
    monkeypatch.setattr(Base, "metadata", MetaData())
    assert render() == baseline
    assert baseline.count("CREATE TABLE ") == 30
    assert baseline.count("DROP TABLE ") == 30
