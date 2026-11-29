"""Authenticated encryption for secrets kept in the database (OAuth refresh tokens).

AES-256-GCM with a key derived from PAPERTRAIL_SECRET_KEY by HKDF (its own `info`, so the JWT signing key and
this key never coincide). Rotating the secret key makes stored tokens unreadable: affected connections then
ask the user to reconnect, which is the safe failure.
"""

from __future__ import annotations

import base64
import os
from functools import lru_cache

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from papertrail.core.config import get_settings

_PREFIX = "v1:"


class DecryptionError(Exception):
    pass


@lru_cache(maxsize=4)
def _key(secret: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b"papertrail", info=b"token-encryption-v1").derive(
        secret.encode()
    )


def encrypt(plaintext: str, *, context: str) -> str:
    """`context` (e.g. a connection id) is bound as associated data: a ciphertext moved to another row fails."""
    nonce = os.urandom(12)
    ct = AESGCM(_key(get_settings().secret_key.get_secret_value())).encrypt(
        nonce, plaintext.encode(), context.encode()
    )
    return _PREFIX + base64.urlsafe_b64encode(nonce + ct).decode()


def decrypt(token: str, *, context: str) -> str:
    if not token.startswith(_PREFIX):
        raise DecryptionError("unknown format")
    raw = base64.urlsafe_b64decode(token[len(_PREFIX) :])
    try:
        pt = AESGCM(_key(get_settings().secret_key.get_secret_value())).decrypt(
            raw[:12], raw[12:], context.encode()
        )
    except InvalidTag as e:
        raise DecryptionError("ciphertext does not verify") from e
    return pt.decode()
