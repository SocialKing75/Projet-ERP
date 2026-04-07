"""
Dashboard schemas
"""

from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel


class DashboardStatsResponse(BaseModel):
    """Dashboard statistics"""
    total_workflows: int
    running_workflows: int
    completed_workflows: int
    failed_workflows: int
    success_rate: float
    avg_duration_minutes: float
    last_updated: datetime


class DashboardTimelineEvent(BaseModel):
    """Timeline event"""
    workflow_id: str
    event: str
    timestamp: datetime
    status: str
    details: Dict[str, Any] = {}


class DashboardTimelineResponse(BaseModel):
    """Dashboard timeline"""
    events: list[DashboardTimelineEvent]
    total: int
