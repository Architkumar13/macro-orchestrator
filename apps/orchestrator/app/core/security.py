import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any

import httpx
from fastapi import Header, HTTPException, Request, status
from jose import jwt

from app.core.config import get_settings


@dataclass
class ClerkVerifier:
    jwks: dict[str, Any]

    def verify(self, token: str) -> dict[str, Any]:
        try:
            unverified_header = jwt.get_unverified_header(token)
        except Exception as e:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token header") from e
        kid = unverified_header.get("kid")
        key = next((k for k in self.jwks["keys"] if k["kid"] == kid), None)
        if key is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "unknown signing key")
        try:
            # Hardcode RS256: trusting JWK's alg field would allow algorithm-
            # confusion attacks. Clerk signs exclusively with RS256.
            # verify_aud=False because we don't bind an audience claim;
            # verify_iss is effectively a no-op without issuer= (single-tenant MVP).
            decoded: dict[str, Any] = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                options={"verify_aud": False},
            )
            return decoded
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token") from e


_verifier: ClerkVerifier | None = None
_jwks_fetched_at: float = 0.0


async def get_clerk_verifier() -> ClerkVerifier:
    global _verifier, _jwks_fetched_at
    now = time.time()
    if _verifier is None or now - _jwks_fetched_at > 3600:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(get_settings().clerk_jwks_url)
            r.raise_for_status()
            _verifier = ClerkVerifier(jwks=r.json())
            _jwks_fetched_at = now
    return _verifier


async def require_user(authorization: str = Header(...)) -> str:
    """FastAPI dependency. Returns Clerk user_id (sub claim)."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing Bearer token")
    token = authorization.removeprefix("Bearer ")
    verifier = await get_clerk_verifier()
    claims = verifier.verify(token)
    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing sub claim")
    return sub


async def require_user_sse(
    request: Request,
    authorization: str | None = Header(default=None),
) -> str:
    """SSE-friendly variant: accepts ``?token=...`` query param.

    Browser EventSource cannot set custom headers, so the token must travel
    in the URL. Authorization header still works for non-browser clients.
    """
    token: str | None = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")
    elif "token" in request.query_params:
        token = request.query_params["token"]
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing token")
    verifier = await get_clerk_verifier()
    claims = verifier.verify(token)
    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing sub claim")
    return sub


async def require_user_with_jwt(authorization: str = Header(...)) -> tuple[str, str]:
    """Like require_user, but returns (user_id, raw_token) so downstream
    workflows can forward the bearer to the inventory service over HTTPS.
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing Bearer token")
    token = authorization.removeprefix("Bearer ")
    verifier = await get_clerk_verifier()
    claims = verifier.verify(token)
    sub = claims.get("sub")
    if not isinstance(sub, str) or not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing sub claim")
    return sub, token


def hmac_sign(secret: str, body: bytes) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def hmac_verify(secret: str, body: bytes, signature: str) -> bool:
    return hmac.compare_digest(hmac_sign(secret, body), signature)
