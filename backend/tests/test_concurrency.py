"""Concurrency tests for conversation saves, run against real Postgres.

Prepared before recording: imports and fixtures. The tests themselves are written on camera.
"""
import os, uuid
from concurrent.futures import ThreadPoolExecutor
import pytest
from app.config import get_settings
from app.store import Store


@pytest.fixture
def store(monkeypatch):
    url = os.environ.get("TEST_DATABASE_URL") or pytest.skip("needs Postgres")
    monkeypatch.setattr(get_settings(), "database_url", url)
    return Store()


@pytest.fixture
def conv(store):
    """A fresh (user_id, conversation_id) pair."""
    return store.create_user(f"u{uuid.uuid4().hex[:6]}", "h"), uuid.uuid4().hex
