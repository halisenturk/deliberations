"""Envelope encryption for a small one-user web app.

The stored documents must be unreadable for anyone who only has the database file or a copy of it:
a stolen disk, a leaked backup, or a curious administrator who opens the file.

  - A random DATA KEY encrypts every document (AES-256-GCM).
  - The data key itself is never written in clear. Two locked copies are stored:
        1. locked with a key derived from the password        (scrypt)
        2. locked with a key derived from a recovery code     (scrypt)
  - After login the data key goes to the browser, in an HttpOnly, Secure, SameSite=Strict cookie. The server reads it
    from the request, uses it, and forgets it.

Changing the password only re-locks the data key: no document has to be encrypted again.
Losing both the password and the recovery code means losing the data. That is the point, and the app says so.

What it does not protect against: somebody who controls the running server can read the key while a request is served.
"""
import base64
import hashlib
import json
import os
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

SCRYPT_N = 2 ** 16                               # makes each password guess slow and memory-hungry
PREFIX = "enc1:"                                 # version mark: the format can change later
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"    # no 0/O, no 1/I
PURPOSE = b"data-key"                            # bound to the locked key: it cannot be swapped with another ciphertext


class WrongKey(Exception):
    """Wrong password, recovery code or data key. The caller does not learn which part failed."""


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _derive(secret: str, salt: bytes) -> bytes:
    return Scrypt(salt=salt, length=32, n=SCRYPT_N, r=8, p=1).derive(secret.encode())


def new_data_key() -> bytes:
    return AESGCM.generate_key(bit_length=256)


def fingerprint(data_key: bytes) -> str:
    """Stored next to the locked copies, to recognise a valid key quickly without revealing it."""
    return hashlib.sha256(b"vault:" + data_key).hexdigest()


def new_recovery_code() -> str:
    """For example K7QM-2XPA-9DWE-L4TR-H8NC (about 100 bits)."""
    raw = "".join(secrets.choice(ALPHABET) for _ in range(20))
    return "-".join(raw[i:i + 4] for i in range(0, 20, 4))


def normalise_code(code: str) -> str:
    """People type codes in lower case, without dashes, with spaces. All of that is fine."""
    raw = "".join(c for c in code.upper() if c.isalnum())
    return "-".join(raw[i:i + 4] for i in range(0, len(raw), 4))


def lock(data_key: bytes, secret: str) -> str:
    salt, nonce = os.urandom(16), os.urandom(12)
    return ".".join(map(_b64, (salt, nonce, AESGCM(_derive(secret, salt)).encrypt(nonce, data_key, PURPOSE))))


def unlock(locked: str, secret: str) -> bytes:
    try:
        salt, nonce, body = map(_unb64, locked.split("."))
        return AESGCM(_derive(secret, salt)).decrypt(nonce, body, PURPOSE)
    except (InvalidTag, ValueError) as error:
        raise WrongKey from error


def encrypt(data_key: bytes, value) -> str:
    nonce = os.urandom(12)
    body = AESGCM(data_key).encrypt(nonce, json.dumps(value, ensure_ascii=False).encode(), None)
    return f"{PREFIX}{_b64(nonce)}.{_b64(body)}"


def decrypt(data_key: bytes, text: str):
    if not text.startswith(PREFIX):
        raise WrongKey("not an encrypted value")
    try:
        nonce, body = map(_unb64, text[len(PREFIX):].split("."))
        return json.loads(AESGCM(data_key).decrypt(nonce, body, None))
    except (InvalidTag, ValueError) as error:
        raise WrongKey from error
