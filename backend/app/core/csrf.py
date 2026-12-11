"""Double-submit CSRF validation for cookie-authenticated mutations."""

import hmac

from fastapi import HTTPException, Request


async def require_csrf(request: Request) -> None:
    if not (request.cookies.get("dayloom_access") or request.cookies.get("dayloom_refresh")):
        return
    cookie_token = request.cookies.get("dayloom_csrf", "")
    header_token = request.headers.get("x-csrf-token", "")
    if not cookie_token or not header_token or not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=403, detail="CSRF validation failed")
