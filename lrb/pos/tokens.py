"""Secrets for devices and pairing codes. Nothing here touches the database."""
import hashlib
import hmac
import secrets

from django.conf import settings

from lrb.pos.constants import PAIRING_CODE_ALPHABET, PAIRING_CODE_LENGTH


def _keyed_hash(purpose: str, value: str) -> str:
    key = f"lrb.pos.{purpose}".encode() + settings.SECRET_KEY.encode()
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def new_device_token() -> str:
    return secrets.token_urlsafe(32)  # 256 bits


def hash_device_token(token: str) -> str:
    return _keyed_hash("device", token)


def new_pairing_code() -> str:
    return "".join(secrets.choice(PAIRING_CODE_ALPHABET) for _ in range(PAIRING_CODE_LENGTH))


def normalize_pairing_code(raw: str) -> str:
    return "".join(ch for ch in (raw or "").upper() if ch.isalnum())


def hash_pairing_code(code: str) -> str:
    return _keyed_hash("pairing", normalize_pairing_code(code))


def format_pairing_code(code: str) -> str:
    half = PAIRING_CODE_LENGTH // 2
    return f"{code[:half]}-{code[half:]}"
