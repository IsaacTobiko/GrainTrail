import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models, ratelimit
from app.config import settings
from app.database import Base, get_db
from app.main import app

TEST_URL = settings.database_url.rsplit("/", 1)[0] + "/graintrail_test"


@pytest.fixture()
def client(monkeypatch):
    ratelimit.reset()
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
        user_client = TestClient(app)
        user_client.post("/auth/start", json={"phone": phone})
        res = user_client.post("/auth/verify-otp", json={"phone": phone, "code": "123456"})
        user_client.post(
            "/auth/complete-signup",
            json={
                "signup_token": res.json()["signup_token"],
                "first_name": "Test",
                "last_name": "User",
                "role": role,
            },
        )
        user_client.post("/auth/start", json={"phone": phone})
        user_client.post("/auth/verify-otp", json={"phone": phone, "code": "123456"})
        return user_client

    return _register