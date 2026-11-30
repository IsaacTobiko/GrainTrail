import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.config import settings
from app.database import Base, get_db
from app.main import app

TEST_URL = settings.database_url.rsplit("/", 1)[0] + "/graintrail_test"


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(TEST_URL)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr("app.routers.auth.generate_code", lambda: "123456")
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def register(client):
    def _register(phone, role):
        client.post("/auth/signup", json={"first_name": "Test", "last_name": "User", "phone": phone, "role": role})
        res = client.post("/auth/verify-otp", json={"phone": phone, "code": "123456"})
        return {"Authorization": f"Bearer {res.json()['access_token']}"}

    return _register