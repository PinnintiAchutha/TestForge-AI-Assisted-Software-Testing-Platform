"""Pytest fixtures for TestForge using lightweight in-memory SQLite."""

import os

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["SECRET_KEY"] = "pytest-secret-key-for-testing-minimum-32-bytes-long"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.core.database as db_mod
from app.core.database import Base, get_db
from app.core.security import hash_password
from app.main import app
from app.models.system import NotificationPreference
from app.models.user import Role, User
from app.services.auth_service import ensure_roles_and_permissions

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Point app's core database engine/session to the shared in-memory engine for lifespan & bg tasks
db_mod.engine = engine
db_mod.SessionLocal = TestingSessionLocal
db_mod.init_db = lambda: Base.metadata.create_all(bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    ensure_roles_and_permissions(db)
    roles = {r.name: r for r in db.query(Role).all()}
    for uname, email, role_name, full in [
        ("test_admin", "admin_test@testforge.io", "admin", "Test Admin"),
        ("test_qa", "qa_test@testforge.io", "qa_engineer", "Test QA"),
        ("test_dev", "dev_test@testforge.io", "developer", "Test Dev"),
        ("test_pm", "pm_test@testforge.io", "project_manager", "Test PM"),
    ]:
        if not db.query(User).filter(User.username == uname).first():
            u = User(
                email=email,
                username=uname,
                full_name=full,
                password_hash=hash_password("StrongPass@123"),
                role_id=roles[role_name].id,
                is_active=True,
            )
            db.add(u)
            db.flush()
            db.add(NotificationPreference(user_id=u.id))
    db.commit()
    db.close()
    yield
    engine.dispose()


@pytest.fixture()
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _login(client: TestClient, identifier: str) -> str:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email_or_username": identifier, "password": "StrongPass@123"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture()
def admin_headers(client):
    return {"Authorization": f"Bearer {_login(client, 'test_admin')}"}


@pytest.fixture()
def qa_headers(client):
    return {"Authorization": f"Bearer {_login(client, 'test_qa')}"}


@pytest.fixture()
def dev_headers(client):
    return {"Authorization": f"Bearer {_login(client, 'test_dev')}"}
