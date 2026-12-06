"""Background job response schema."""

import uuid
from datetime import datetime

from pydantic import BaseModel


class JobRead(BaseModel):
    id: uuid.UUID
    job_type: str
    status: str
    created_at: datetime
