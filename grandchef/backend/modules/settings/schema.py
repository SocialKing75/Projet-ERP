"""
Settings schemas
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class ServiceStatus(BaseModel):
    """Status of an external service"""
    name: str
    status: str  # "ok", "error", "unavailable"
    message: Optional[str] = None
    last_checked: Optional[str] = None


class ProjectStatus(BaseModel):
    """Status of a project/feature"""
    key: str
    label: str
    active: bool
    can_launch: bool
    launched: bool
    launched_at: Optional[str] = None
    reason: Optional[str] = None


class ProjectsStatusResponse(BaseModel):
    """List of project statuses"""
    projects: list[ProjectStatus]
    total: int


class ProjectLaunchResponse(BaseModel):
    """Result of launching a project"""
    success: bool
    project: ProjectStatus


class SettingsResponse(BaseModel):
    """Current settings (non-sensitive)"""
    app_name: str
    app_version: str
    debug: bool
    database_url: str
    services: Dict[str, ServiceStatus]


class ServiceTestRequest(BaseModel):
    """Request to test a service"""
    service_name: str


class ServiceTestResponse(BaseModel):
    """Result of service test"""
    service_name: str
    status: str
    message: str
    timestamp: str
