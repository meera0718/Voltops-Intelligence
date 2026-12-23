"""Real Google OAuth 2.0 / OpenID Connect token verification & code exchange service."""
from __future__ import annotations

from functools import lru_cache
from typing import Any

import httpx
import jwt
from fastapi import HTTPException, status

from app.core.config import get_settings

GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
VALID_GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


@lru_cache
def _get_google_jwk_client() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(GOOGLE_JWKS_URL, cache_keys=True)


def verify_google_id_token(id_token: str) -> dict[str, Any]:
    """Cryptographically verify a Google OIDC ID token using Google's official JWKS keys."""
    settings = get_settings()
    if not settings.google_client_id.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured. Set GOOGLE_CLIENT_ID on the backend server.",
        )

    try:
        jwk_client = _get_google_jwk_client()
        signing_key = jwk_client.get_signing_key_from_jwt(id_token)
        claims = jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.google_client_id.strip(),
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google ID token has expired.") from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=f"Invalid Google ID token: {type(exc).__name__}") from exc

    if claims.get("iss") not in VALID_GOOGLE_ISSUERS:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Untrusted Google token issuer.")
    if claims.get("email_verified") is not True:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Google account email is not verified.")
    if not claims.get("email") or not claims.get("sub"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token missing required identity claims.")
    return claims


def exchange_google_auth_code(*, code: str, redirect_uri: str | None = None) -> str:
    """Exchange an OAuth 2.0 authorization code with Google for a signed OIDC ID token."""
    settings = get_settings()
    if not settings.google_client_id.strip() or not settings.google_client_secret.strip():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth authorization code flow requires GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
        )

    try:
        resp = httpx.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.google_client_id.strip(),
                "client_secret": settings.google_client_secret.strip(),
                "redirect_uri": redirect_uri or settings.google_redirect_uri,
                "grant_type": "authorization_code",
            },
            timeout=10.0,
        )
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Failed to reach Google OAuth endpoint.") from exc

    if resp.status_code != 200:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google authorization code exchange failed.")

    data = resp.json()
    raw_id_token = data.get("id_token")
    if not raw_id_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Google token response omitted id_token.")
    return str(raw_id_token)
