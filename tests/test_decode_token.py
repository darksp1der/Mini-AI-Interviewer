import datetime

import jwt
import pytest
from fastapi import HTTPException

from routers.deps import decode_token

_SECRET = "test-secret-key-long-enough-for-hs256"


def _make_token(payload: dict, secret: str = _SECRET) -> str:
    return jwt.encode(payload, secret, algorithm="HS256")


@pytest.fixture(autouse=True)
def patch_secret(monkeypatch):
    monkeypatch.setattr("routers.deps.SECRET", _SECRET)


def test_valid_token():
    token = _make_token(
        {
            "session_id": "abc-123",
            "exp": datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=1),
        }
    )
    assert decode_token(token)["session_id"] == "abc-123"


def test_expired_token():
    token = _make_token(
        {
            "session_id": "abc-123",
            "exp": datetime.datetime.now(datetime.UTC) - datetime.timedelta(hours=1),
        }
    )
    with pytest.raises(HTTPException) as exc_info:
        decode_token(token)
    assert exc_info.value.status_code == 401
    assert "expired" in exc_info.value.detail.lower()


def test_invalid_token():
    with pytest.raises(HTTPException) as exc_info:
        decode_token("not.a.valid.token")
    assert exc_info.value.status_code == 401


def test_wrong_secret():
    wrong = "wrong-secret-key-long-enough-32b"
    token = _make_token({"session_id": "abc-123"}, secret=wrong)
    with pytest.raises(HTTPException) as exc_info:
        decode_token(token)
    assert exc_info.value.status_code == 401
