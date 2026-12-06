"""Security primitives reserved for future authenticated flows.

Google OAuth and browser session issuance are intentionally not implemented. Drive
credentials must only be persisted after encryption with a separately managed key.
"""

from cryptography.fernet import Fernet, InvalidToken


class CredentialEncryptionError(ValueError):
    """Raised when encrypted provider credentials cannot be safely handled."""


def encrypt_credentials(value: str, key: str) -> bytes:
    try:
        return Fernet(key.encode("ascii")).encrypt(value.encode("utf-8"))
    except (ValueError, TypeError) as exc:
        raise CredentialEncryptionError("A valid Fernet encryption key is required") from exc


def decrypt_credentials(value: bytes, key: str) -> str:
    try:
        return Fernet(key.encode("ascii")).decrypt(value).decode("utf-8")
    except (ValueError, TypeError, InvalidToken, UnicodeDecodeError) as exc:
        raise CredentialEncryptionError("Credentials could not be decrypted") from exc
