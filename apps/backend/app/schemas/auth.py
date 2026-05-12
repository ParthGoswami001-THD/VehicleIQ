from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class AuthVerifyResponse(BaseModel):
    uid: str
    email: str | None
    tenant_id: str | None
    role: str
    is_new_user: bool
