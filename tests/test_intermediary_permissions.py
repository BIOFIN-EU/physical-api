"""
Only users with the intermediaries:write permission (admins and
intermediary managers, auth-api roles) may add, edit and delete
intermediaries; everyone may list them.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.db import get_db
from app.core.settings import settings
from app.main import app
from app.models.case_data import Intermediary
from app.workflows.activities import SessionLocal

BASE = "/api/intermediaries"


async def fresh_db():
    # Each request runs in a new event loop: connections that aren't pooled across loops.
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    try:
        async with AsyncSession(engine, expire_on_commit=False) as session:
            yield session
    finally:
        await engine.dispose()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "INTERNAL_API_SECRET", "test-secret")
    app.dependency_overrides[get_db] = fresh_db
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)


def _headers(*permissions: str) -> dict:
    return {
        "X-Internal-Secret": "test-secret",
        "X-User-Id": str(uuid.uuid4()),
        "X-User-Roles": "user",
        "X-User-Permissions": ",".join(permissions),
    }


def test_only_intermediary_writers_may_change_intermediaries(client):
    user, writer = _headers(), _headers("intermediaries:write")
    name = f"Perm test {uuid.uuid4().hex[:6]}"
    try:
        assert client.post(BASE, json={"name": name}, headers=user).status_code == 403

        created = client.post(BASE, json={"name": name}, headers=writer)
        assert created.status_code == 201, created.text
        item_id = created.json()["id"]

        assert client.get(BASE, headers=user).status_code == 200
        assert client.get(f"{BASE}/{item_id}", headers=user).status_code == 200

        assert client.patch(f"{BASE}/{item_id}", json={"notes": "x"}, headers=user).status_code == 403
        assert client.delete(f"{BASE}/{item_id}", headers=user).status_code == 403

        assert client.patch(f"{BASE}/{item_id}", json={"notes": "x"}, headers=writer).status_code == 200
        assert client.delete(f"{BASE}/{item_id}", headers=writer).status_code == 204
    finally:
        with SessionLocal() as session:
            session.execute(delete(Intermediary).where(Intermediary.name == name))
            session.commit()
