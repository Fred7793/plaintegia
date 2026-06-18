"""Integration tests for the PlaintegIA API."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db.database import Base, get_db
from app.core.security import hash_password
from app.db.database import UserDB

# In-memory SQLite for tests
TEST_DB_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestSession()
    # Seed users
    if not db.query(UserDB).filter(UserDB.username == "officier_test").first():
        db.add(UserDB(username="officier_test", email="off@test.fr",
                      hashed_password=hash_password("test1234"), role="officier"))
    if not db.query(UserDB).filter(UserDB.username == "plaignant_test").first():
        db.add(UserDB(username="plaignant_test", email="plai@test.fr",
                      hashed_password=hash_password("test1234"), role="plaignant"))
    db.commit()
    db.close()
    app.dependency_overrides[get_db] = override_get_db
    yield
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def officier_token(client):
    r = client.post("/api/auth/login", data={"username": "officier_test", "password": "test1234"})
    return r.json()["access_token"]


@pytest.fixture
def plaignant_token(client):
    r = client.post("/api/auth/login", data={"username": "plaignant_test", "password": "test1234"})
    return r.json()["access_token"]


# ── Auth ─────────────────────────────────────────────────────────────────────

def test_login_success(client):
    r = client.post("/api/auth/login", data={"username": "officier_test", "password": "test1234"})
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert r.json()["role"] == "officier"


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", data={"username": "officier_test", "password": "wrong"})
    assert r.status_code == 401


def test_register(client):
    r = client.post("/api/auth/register", json={
        "username": "nouveau", "email": "new@test.fr",
        "password": "secure123", "role": "plaignant",
    })
    assert r.status_code == 201


# ── Complaints ────────────────────────────────────────────────────────────────

def test_submit_complaint_anonymous(client):
    r = client.post("/api/complaints/", json={
        "text": "Agression physique grave dans le metro hier soir. Je suis blesse.",
        "submitter_name": "Jean Test",
        "submitter_email": "jean@test.fr",
        "channel": "web",
    })
    assert r.status_code == 201
    assert r.json()["id"] == 1


def test_list_complaints_requires_auth(client):
    r = client.get("/api/complaints/")
    assert r.status_code == 401


def test_list_complaints_officier(client, officier_token):
    # Submit first
    client.post("/api/complaints/", json={
        "text": "Test plainte pour listing. Vol de vehicule dans le parking.",
        "submitter_name": "Test User",
        "submitter_email": "t@t.fr",
        "channel": "web",
    })
    r = client.get("/api/complaints/", headers={"Authorization": f"Bearer {officier_token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_plaignant_cannot_list(client, plaignant_token):
    r = client.get("/api/complaints/", headers={"Authorization": f"Bearer {plaignant_token}"})
    assert r.status_code == 403


# ── Anonymizer ────────────────────────────────────────────────────────────────

def test_anonymizer():
    from app.services.anonymizer import anonymize
    text = "Contactez-moi à jean.dupont@gmail.com ou au 06 12 34 56 78. Code postal 75011."
    result = anonymize(text)
    assert "[EMAIL]" in result
    assert "[TEL]" in result
    assert "jean.dupont@gmail.com" not in result
    assert "06 12 34 56 78" not in result


# ── Health ────────────────────────────────────────────────────────────────────

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# ── Dashboard ─────────────────────────────────────────────────────────────────

def test_stats(client, officier_token):
    r = client.get("/api/dashboard/stats", headers={"Authorization": f"Bearer {officier_token}"})
    assert r.status_code == 200
    assert "total" in r.json()
