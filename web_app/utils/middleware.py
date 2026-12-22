from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from shared.config.settings_env import settings

NOINDEX_PREFIXES = ("/user/", "/parsing/", f"/{settings.ADMIN_URL}", "/api/")

class NoIndexMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path == "/user" or any(path.startswith(p) for p in NOINDEX_PREFIXES):
            response.headers["X-Robots-Tag"] = "noindex, nofollow"
        return response

