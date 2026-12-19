"""Unit tests for the Clock++ AES-256-GCM E2EE envelope engine."""
import pytest

from clockpp_mcp.crypto import E2EE_PREFIX, AesGcmEngine


def test_generate_key_and_encrypt_decrypt_roundtrip():
    key = AesGcmEngine.generate_key()
    engine = AesGcmEngine(key, key_id="phone-k1")

    ciphertext = engine.encrypt_field("Renew Passport 2028")
    assert ciphertext.startswith(f"{E2EE_PREFIX}phone-k1:")
    assert AesGcmEngine.is_encrypted(ciphertext) is True
    assert "Passport" not in ciphertext

    # Random 12-byte nonces produce distinct ciphertexts for identical plaintexts
    ciphertext2 = engine.encrypt_field("Renew Passport 2028")
    assert ciphertext != ciphertext2

    assert engine.decrypt_field(ciphertext) == "Renew Passport 2028"
    assert engine.decrypt_field(ciphertext2) == "Renew Passport 2028"


def test_decrypt_passes_through_unencrypted_plaintext():
    engine = AesGcmEngine(AesGcmEngine.generate_key())
    assert AesGcmEngine.is_encrypted("Morning Standup") is False
    assert engine.decrypt_field("Morning Standup") == "Morning Standup"


def test_tampered_ciphertext_and_invalid_keys_raise():
    engine = AesGcmEngine(AesGcmEngine.generate_key())
    other = AesGcmEngine(AesGcmEngine.generate_key())

    ct = engine.encrypt_field("Secret Note")
    with pytest.raises(Exception):
        other.decrypt_field(ct)

    with pytest.raises(ValueError):
        AesGcmEngine("c2hvcnQ")  # too short

    with pytest.raises(ValueError):
        AesGcmEngine(AesGcmEngine.generate_key(), key_id="bad:id")
