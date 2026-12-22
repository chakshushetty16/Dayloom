"""Pure Phase 2 security and upload validation tests."""

import tempfile
import uuid

import pytest
from fastapi import HTTPException, UploadFile

from app.core.config import Settings
from app.core.security import (
    CredentialEncryptionError,
    create_access_token,
    decode_access_token,
    decrypt_credentials,
    decrypt_oauth_state,
    drive_encryption_key,
    encrypt_credentials,
    encrypt_oauth_state,
    hash_secret,
)
from app.integrations.google import oauth
from app.utils.file_validation import safe_filename, validate_upload


def test_access_token_is_bound_to_user_session_and_type(test_settings):
    user_id, session_id = uuid.uuid4(), uuid.uuid4()

    claims = decode_access_token(
        create_access_token(user_id, session_id, test_settings), test_settings
    )

    assert claims["sub"] == str(user_id)
    assert claims["sid"] == str(session_id)
    assert claims["typ"] == "access"


def test_oauth_verifier_encryption_is_domain_separated(test_settings):
    encrypted = encrypt_oauth_state("verifier-value", test_settings)

    assert decrypt_oauth_state(encrypted, test_settings) == "verifier-value"
    with pytest.raises(CredentialEncryptionError):
        decrypt_credentials(encrypted, test_settings.secret_key.get_secret_value())


def test_drive_credentials_are_encrypted_and_hashes_are_one_way(test_settings):
    key = drive_encryption_key(test_settings)
    cipher_text = encrypt_credentials('{"refresh_token":"secret"}', key)

    assert b"secret" not in cipher_text
    assert decrypt_credentials(cipher_text, key) == '{"refresh_token":"secret"}'
    assert hash_secret("refresh-token") != "refresh-token"


def test_drive_key_is_required():
    with pytest.raises(CredentialEncryptionError):
        drive_encryption_key(Settings(_env_file=None))


def test_safe_filename_removes_path_and_controls():
    assert safe_filename("../../family photo?.jpg") == "family photo_.jpg"


@pytest.mark.asyncio
async def test_upload_validates_extension_signature_type_and_size(test_settings):
    payload = b"\x89PNG\r\n\x1a\n" + b"x" * 16
    upload_file = tempfile.SpooledTemporaryFile()
    upload_file.write(payload)
    upload_file.seek(0)
    upload = UploadFile(
        filename="photo.png", file=upload_file, headers={"content-type": "image/png"}
    )

    validated = await validate_upload(upload, test_settings)

    assert (validated.mime_type, validated.category, validated.file_size) == (
        "image/png",
        "photo",
        len(payload),
    )

    bad_file = tempfile.SpooledTemporaryFile()
    bad_file.write(b"not a png")
    bad_file.seek(0)
    bad = UploadFile(filename="photo.png", file=bad_file, headers={"content-type": "image/png"})
    with pytest.raises(HTTPException) as error:
        await validate_upload(bad, test_settings)
    assert error.value.status_code == 415

    too_large_file = tempfile.SpooledTemporaryFile()
    too_large_file.write(b"\xff\xd8\xff" + b"x" * (test_settings.max_upload_size_bytes + 1))
    too_large_file.seek(0)
    too_large = UploadFile(
        filename="large.jpg", file=too_large_file, headers={"content-type": "image/jpeg"}
    )
    with pytest.raises(HTTPException) as error:
        await validate_upload(too_large, test_settings)
    assert error.value.status_code == 413


@pytest.mark.asyncio
async def test_google_identity_checks_nonce_and_verified_email(monkeypatch, test_settings):
    claims = {
        "sub": "google-subject",
        "email": "USER@example.com",
        "email_verified": True,
        "nonce": "expected",
        "name": "Example User",
    }
    monkeypatch.setattr(oauth.id_token, "verify_oauth2_token", lambda *args: claims)

    async def run_inline(function, *args):
        return function(*args)

    monkeypatch.setattr(oauth.asyncio, "to_thread", run_inline)

    identity = await oauth.verify_identity("signed-token", test_settings, "expected")

    assert identity.subject == "google-subject"
    assert identity.email == "user@example.com"
    assert identity.full_name == "Example User"
    with pytest.raises(oauth.GoogleOAuthError):
        await oauth.verify_identity("signed-token", test_settings, "wrong-nonce")

    claims["email_verified"] = False
    with pytest.raises(oauth.GoogleOAuthError):
        await oauth.verify_identity("signed-token", test_settings, "expected")
