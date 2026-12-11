"""Pydantic v2 schemas for Logs & WebSocket realtime streams."""

from typing import List, Optional

from pydantic import BaseModel, Field


class RecentLogsResponse(BaseModel):
    file: Optional[str] = None
    lines: List[str] = Field(default_factory=list)
