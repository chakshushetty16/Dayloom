"""Authentication contract schemas; no authentication provider is active yet."""

from pydantic import BaseModel, EmailStr


class MagicLinkRequest(BaseModel):
    email: EmailStr
