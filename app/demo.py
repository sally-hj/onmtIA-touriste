"""Contrôle d’accès et budget de l’instance de démonstration."""

from base64 import b64encode
from collections import deque
from os import environ
from secrets import compare_digest
from time import monotonic

from fastapi.responses import JSONResponse


def credentials():
    user = environ.get("ONMT_DEMO_USER", "")
    password = environ.get("ONMT_DEMO_PASSWORD", "")
    if not user or ":" in user or len(password) < 16:
        raise RuntimeError("Identifiants de démonstration absents ou invalides.")
    return b"Basic " + b64encode(f"{user}:{password}".encode())


def install_demo_guard(app):
    expected = credentials()
    calls = deque()

    @app.middleware("http")
    async def protect(request, call_next):
        if request.method == "GET" and request.url.path == "/health":
            return await call_next(request)
        if not compare_digest(request.headers.get("authorization", "").encode(), expected):
            return JSONResponse(
                {"detail": "Authentification requise."},
                401,
                headers={"WWW-Authenticate": 'Basic realm="ONMT Demo", charset="UTF-8"'},
            )
        if request.method == "POST" and request.url.path in {"/chat", "/rapport.pdf"}:
            length = request.headers.get("content-length", "")
            if not length.isascii() or not length.isdecimal():
                return JSONResponse({"detail": "Content-Length requis."}, 411)
            if len(length) > 5 or int(length) > 16_384:
                return JSONResponse({"detail": "Requête trop volumineuse."}, 413)
            now = monotonic()
            while calls and now - calls[0] >= 60:
                calls.popleft()
            if len(calls) >= 12:
                return JSONResponse(
                    {"detail": "Quota de démonstration atteint."},
                    429,
                    headers={"Retry-After": "60"},
                )
            calls.append(now)
        return await call_next(request)
