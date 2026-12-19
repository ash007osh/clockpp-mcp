"""AES-256-GCM E2EE envelope helper matching the Clock++ mobile client wire format."""
from __future__ import annotations

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

E2EE_PREFIX = "e2ee:v1:"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


class AesGcmEngine:
    """Client-side AES-256-GCM field encryption engine.

    Wire format: ``e2ee:v1:<key_id>:<base64url(12-byte-nonce || ciphertext || 16-byte-tag)>``.
    """

    def __init__(self, key_b64: str, key_id: str = "default") -> None:
        raw_key = _b64url_decode(key_b64.strip())
        if len(raw_key) != 32:
            raise ValueError("AES-256-GCM key must decode to exactly 32 bytes")
        if not key_id or ":" in key_id:
            raise ValueError("key_id must be non-empty and must not contain ':'")
        self._aesgcm = AESGCM(raw_key)
        self.key_id = key_id

    @staticmethod
    def generate_key() -> str:
        """Generate a URL-safe base64 256-bit symmetric key."""
        return _b64url_encode(os.urandom(32))

    @staticmethod
    def is_encrypted(value: str | None) -> bool:
        """Return True if value carries the ``e2ee:v1:`` envelope prefix."""
        return bool(value and value.startswith(E2EE_PREFIX))

    def encrypt_field(self, plaintext: str) -> str:
        """Encrypt UTF-8 plaintext into ``e2ee:v1:<key_id>:<b64url>`` format."""
        nonce = os.urandom(12)
        ct_and_tag = self._aesgcm.encrypt(nonce, plaintext.encode("utf-8"), None)
        return f"{E2EE_PREFIX}{self.key_id}:{_b64url_encode(nonce + ct_and_tag)}"

    def decrypt_field(self, value: str) -> str:
        """Decrypt an ``e2ee:v1:<key_id>:<b64url>`` envelope back to UTF-8 text."""
        if not self.is_encrypted(value):
            return value
        parts = value.split(":", 3)
        if len(parts) != 4 or parts[0] != "e2ee" or parts[1] != "v1":
            raise ValueError("Malformed E2EE envelope")
        raw = _b64url_decode(parts[3])
        if len(raw) < 28:
            raise ValueError("Ciphertext envelope too short")
        nonce, ct_and_tag = raw[:12], raw[12:]
        plaintext = self._aesgcm.decrypt(nonce, ct_and_tag, None)
        return plaintext.decode("utf-8")
