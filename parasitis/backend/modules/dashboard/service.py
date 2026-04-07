"""
Dashboard service - Statistics and analytics
"""

from datetime import datetime
from typing import Dict, Any

from backend.common import get_logger
from ..workflows.service import workflow_service

logger = get_logger("chef.dashboard.service")

# Status constants
_STATUS_RUNNING = "running"
_STATUS_DONE = "done"
_STATUS_FAILED = "failed"


class DashboardService:
    """Service for dashboard statistics"""
    
    @classmethod
    def get_stats(cls) -> Dict[str, Any]:
        """Get dashboard statistics"""
        workflows, total = workflow_service.list_workflows(page=1, page_size=1000)
        
        stats = {
            "total_workflows": total,
            "running_workflows": sum(1 for w in workflows if w.get("status") == _STATUS_RUNNING),
            "completed_workflows": sum(1 for w in workflows if w.get("status") == _STATUS_DONE),
            "failed_workflows": sum(1 for w in workflows if w.get("status") == _STATUS_FAILED),
            "success_rate": 0.0,
            "avg_duration_minutes": 0.0,
            "last_updated": datetime.now(),
        }
        
        # Calculate success rate
        if total > 0:
            stats["success_rate"] = (stats["completed_workflows"] / total) * 100
        
        # Calculate average duration
        durations = []
        for workflow in workflows:
            started = workflow.get("started_at")
            completed = workflow.get("completed_at")
            if started and completed:
                duration = (completed - started).total_seconds() / 60
                durations.append(duration)
        
        if durations:
            stats["avg_duration_minutes"] = sum(durations) / len(durations)
        
        return stats
    
    @classmethod
    def get_timeline(cls, limit: int = 20) -> list:
        """Get recent workflow events"""
        workflows, _ = workflow_service.list_workflows(page=1, page_size=limit)
        
        events = []
        for workflow in workflows:
            events.append({
                "workflow_id": workflow.get("item_id"),
                "event": f"Workflow {workflow.get('status')}",
                "timestamp": workflow.get("started_at", datetime.now()),
                "status": workflow.get("status"),
                "details": {
                    "board_id": workflow.get("board_id"),
                },
            })
        
        return events


dashboard_service = DashboardService()
