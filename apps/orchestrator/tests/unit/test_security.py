import base64
import time

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from jose import jwt

from app.core.security import ClerkVerifier, hmac_sign, hmac_verify


def _b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


@pytest.fixture
def keypair():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_numbers = key.public_key().public_numbers()
    jwk = {
        "kty": "RSA",
        "kid": "test-kid",
        "use": "sig",
        "alg": "RS256",
        "n": _b64u(pub_numbers.n.to_bytes((pub_numbers.n.bit_length() + 7) // 8, "big")),
        "e": _b64u(pub_numbers.e.to_bytes((pub_numbers.e.bit_length() + 7) // 8, "big")),
    }
    return private_pem, jwk


def test_clerk_verifier_accepts_valid_token(keypair):
    private_pem, jwk = keypair
    verifier = ClerkVerifier(jwks={"keys": [jwk]})
    token = jwt.encode(
        {"sub": "user_abc", "iat": int(time.time()), "exp": int(time.time()) + 60},
        private_pem,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    claims = verifier.verify(token)
    assert claims["sub"] == "user_abc"


def test_clerk_verifier_rejects_expired_token(keypair):
    private_pem, jwk = keypair
    verifier = ClerkVerifier(jwks={"keys": [jwk]})
    token = jwt.encode(
        {"sub": "user_abc", "iat": int(time.time()) - 120, "exp": int(time.time()) - 60},
        private_pem,
        algorithm="RS256",
        headers={"kid": "test-kid"},
    )
    with pytest.raises(HTTPException):
        verifier.verify(token)


def test_hmac_sign_then_verify_roundtrip():
    secret = "my-secret"
    body = b'{"foo":"bar"}'
    sig = hmac_sign(secret, body)
    assert hmac_verify(secret, body, sig) is True
    assert hmac_verify(secret, body + b"x", sig) is False
