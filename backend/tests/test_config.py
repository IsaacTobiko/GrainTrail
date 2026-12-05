import pytest
from pydantic import ValidationError

from app.config import Settings


def test_short_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(database_url="postgresql://x", secret_key="short")


def test_long_secret_key_is_accepted():
    settings = Settings(database_url="postgresql://x", secret_key="a" * 32)
    assert settings.secret_key == "a" * 32