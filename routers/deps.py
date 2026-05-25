import os

import jwt
from dotenv import load_dotenv
from fastapi import HTTPException

load_dotenv()

SECRET = os.getenv("SECRET", "")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as e:
        raise HTTPException(401, "Token expired") from e
    except jwt.InvalidTokenError as e:
        raise HTTPException(401, "Invalid token") from e
