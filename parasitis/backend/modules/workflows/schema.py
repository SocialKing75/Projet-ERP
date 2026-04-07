"""
Schemas for Workflows module
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class WorkflowStatus(str, Enum):
    """Workflow status"""
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    WAITING_KIZEO = "waiting_kizeo"
    CANCELLED = "cancelled"


class WorkflowStepSchema(BaseModel):
    """Single workflow step"""
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    summary: Optional[str] = None
    export_name: Optional[str] = None
    additional_data: Dict[str, Any] = Field(default_factory=dict)


class WorkflowRequest(BaseModel):
    """Create workflow request"""
    monday_item_id: str
    board_id: str
    kizeo_form_id: Optional[str] = None


class WorkflowResponse(BaseModel):
    """Workflow response"""
    item_id: str
    board_id: str
    status: WorkflowStatus
    steps: Dict[str, WorkflowStepSchema]
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    
    class Config:
        from_attributes = True


class WorkflowListResponse(BaseModel):
    """List of workflows with pagination"""
    total: int
    page: int
    page_size: int
    workflows: list[WorkflowResponse]


class WorkflowDetailResponse(WorkflowResponse):
    """Detailed workflow information"""
    kizeo_data: Optional[Dict[str, Any]] = None
    pdf_links: Optional[Dict[str, str]] = None
