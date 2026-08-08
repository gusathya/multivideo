import uuid

import pytest
import sqlalchemy as sa

from src.db.migrations.versions import (
    __init__ as _pkg_marker,  # noqa: F401  (ensures package resolves)
)
from importlib import import_module

migration = import_module(
    "src.db.migrations.versions.0001_create_api_keys_and_request_logs"
    .replace("0001_create_api_keys_and_request_logs", "0001_create_api_keys_and_request_logs")
)


@pytest.fixture
def engine():
    return sa.create_engine("sqlite:///:memory:")


@pytest.fixture
def schema(engine):
    metadata = sa.MetaData()
    api_keys = sa.Table("api_keys", metadata, *migration.get_api_keys_columns())
    request_logs = sa.Table("request_logs", metadata, *migration.get_request_logs_columns())
    metadata.create_all(engine)
    return api_keys, request_logs


def test_api_keys_table_accepts_valid_row(engine, schema):
    api_keys, _ = schema
    key_id = str(uuid.uuid4())
    with engine.begin() as conn:
        conn.execute(
            api_keys.insert().values(
                id=key_id,
                key_hash="hashed_secret",
                key_prefix="utak_abc1",
                owner_email="team@example.com",
                status="active",
                rate_limit_tier="standard",
            )
        )
        row = conn.execute(sa.select(api_keys).where(api_keys.c.id == key_id)).fetchone()
    assert row.status == "active"
    assert row.rate_limit_tier == "standard"


def test_api_keys_table_rejects_invalid_status(engine, schema):
    api_keys, _ = schema
    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                api_keys.insert().values(
                    id=str(uuid.uuid4()),
                    key_hash="hashed_secret_2",
                    key_prefix="utak_abc2",
                    owner_email="team@example.com",
                    status="not_a_real_status",
                    rate_limit_tier="free",
                )
            )


def test_request_logs_requires_existing_api_key(engine, schema):
    _, request_logs = schema
    with engine.begin() as conn:
        conn.execute(sa.text("PRAGMA foreign_keys=ON"))
    with pytest.raises(sa.exc.IntegrityError):
        with engine.begin() as conn:
            conn.execute(sa.text("PRAGMA foreign_keys=ON"))
            conn.execute(
                request_logs.insert().values(
                    id=str(uuid.uuid4()),
                    api_key_id="missing-key-id",
                    requested_url="https://example.com",
                    http_method="POST",
                    status_code=200,
                    response_time_ms=120,
                )
            )


@pytest.mark.parametrize("status", ["active", "revoked", "expired"])
def test_validate_api_key_status_accepts_known_values(status):
    assert migration.validate_api_key_status(status) == status


def test_validate_api_key_status_rejects_unknown_value():
    with pytest.raises(ValueError):
        migration.validate_api_key_status("bogus")


@pytest.mark.parametrize("tier", ["free", "standard", "premium", "enterprise"])
def test_validate_rate_limit_tier_accepts_known_values(tier):
    assert migration.validate_rate_limit_tier(tier) == tier


def test_validate_rate_limit_tier_rejects_unknown_value():
    with pytest.raises(ValueError):
        migration.validate_rate_limit_tier("unlimited")
