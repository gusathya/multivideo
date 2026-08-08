import importlib.util
import os

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest

_MODULE_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "src", "migrations", "versions",
    "0001_initial_schema.py",
)
_spec = importlib.util.spec_from_file_location("initial_schema", _MODULE_PATH)
migration = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migration)


@pytest.fixture()
def sqlite_connection():
    engine = sa.create_engine("sqlite://")
    with engine.connect() as conn:
        yield conn


def _run_upgrade(conn: sa.engine.Connection) -> None:
    ctx = MigrationContext.configure(conn)
    operations = Operations(ctx)
    with operations.context():
        migration.upgrade()


def _run_downgrade(conn: sa.engine.Connection) -> None:
    ctx = MigrationContext.configure(conn)
    operations = Operations(ctx)
    with operations.context():
        migration.downgrade()


def test_upgrade_creates_all_expected_tables(sqlite_connection):
    _run_upgrade(sqlite_connection)
    inspector = sa.inspect(sqlite_connection)
    table_names = set(inspector.get_table_names())
    assert {"api_keys", "links", "click_events"}.issubset(table_names)


def test_links_table_has_slug_unique_index(sqlite_connection):
    _run_upgrade(sqlite_connection)
    inspector = sa.inspect(sqlite_connection)
    indexes = inspector.get_indexes("links")
    slug_index = next((idx for idx in indexes if idx["name"] == "ix_links_slug"), None)
    assert slug_index is not None
    assert slug_index["unique"] is True
    assert slug_index["column_names"] == ["slug"]


def test_foreign_key_columns_present_on_dependent_tables(sqlite_connection):
    _run_upgrade(sqlite_connection)
    inspector = sa.inspect(sqlite_connection)

    links_fks = inspector.get_foreign_keys("links")
    assert any(fk["referred_table"] == "api_keys" for fk in links_fks)

    click_event_fks = inspector.get_foreign_keys("click_events")
    assert any(fk["referred_table"] == "links" for fk in click_event_fks)


def test_downgrade_removes_all_tables(sqlite_connection):
    _run_upgrade(sqlite_connection)
    _run_downgrade(sqlite_connection)
    inspector = sa.inspect(sqlite_connection)
    table_names = set(inspector.get_table_names())
    assert table_names.isdisjoint({"api_keys", "links", "click_events"})
