"""
Workflows service - Business logic
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.common import get_logger
from .schema import WorkflowResponse, WorkflowStatus

logger = get_logger("chef.workflows.service")

_PENDING = "pending"
_RUNNING = "running"
_DONE = "done"


class WorkflowService:
    """Service for workflow management"""
    
    # In-memory storage for Phase 1 (will be replaced with DB)
    _workflows: Dict[str, Dict[str, Any]] = {}
    
    @classmethod
    def create_workflow(
        cls,
        item_id: str,
        board_id: str,
        kizeo_form_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new workflow"""
        workflow = {
            "item_id": item_id,
            "board_id": board_id,
            "status": WorkflowStatus.RUNNING,
            "steps": {
                "fetch_monday_item": {"status": _PENDING},
                "open_kizeo": {"status": _PENDING},
                "export_kizeo_pdf": {"status": _PENDING},
                "generate_qrcodes": {"status": _PENDING},
                "insert_fidealis_url": {"status": _PENDING},
                "certigna_seal": {"status": _PENDING},
                "upload_signed_pdf": {"status": _PENDING},
                "update_qrcodes": {"status": _PENDING},
                "notify": {"status": _PENDING},
            },
            "started_at": datetime.now(),
            "completed_at": None,
            "error": None,
        }
        
        cls._workflows[item_id] = workflow
        logger.info(f"[OK] Workflow créé: {item_id}")
        return workflow
    
    @classmethod
    def get_workflow(cls, item_id: str) -> Optional[Dict[str, Any]]:
        """Get workflow by ID"""
        return cls._workflows.get(item_id)
    
    @classmethod
    def list_workflows(
        cls, page: int = 1, page_size: int = 10
    ) -> tuple[List[Dict[str, Any]], int]:
        """List all workflows with pagination"""
        workflows = list(cls._workflows.values())
        total = len(workflows)
        
        start = (page - 1) * page_size
        end = start + page_size
        
        # Sort by started_at descending
        workflows.sort(
            key=lambda w: w.get("started_at") or datetime.min,
            reverse=True
        )
        
        return workflows[start:end], total
    
    @classmethod
    def update_workflow_step(
        cls,
        item_id: str,
        step_name: str,
        status: str,
        error: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update a specific step in a workflow"""
        workflow = cls.get_workflow(item_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {item_id}")
        
        if step_name not in workflow["steps"]:
            raise ValueError(f"Step not found: {step_name}")
        
        workflow["steps"][step_name]["status"] = status
        
        if status == _DONE:
            workflow["steps"][step_name]["completed_at"] = datetime.now()
        
        if error:
            workflow["steps"][step_name]["error"] = error
        
        logger.info(f"[OK] Step {step_name} -> {status}: {item_id}")
        return workflow
    
    @classmethod
    def delete_workflow(cls, item_id: str) -> bool:
        """Delete a workflow"""
        if item_id in cls._workflows:
            del cls._workflows[item_id]
            logger.info(f"[OK] Workflow supprimé: {item_id}")
            return True
        return False
    
    @classmethod
    def retry_workflow(cls, item_id: str) -> Dict[str, Any]:
        """Retry a failed workflow"""
        workflow = cls.get_workflow(item_id)
        if not workflow:
            raise ValueError(f"Workflow not found: {item_id}")
        
        # Reset all steps
        for step in workflow["steps"]:
            workflow["steps"][step]["status"] = _PENDING
        
        workflow["status"] = WorkflowStatus.RUNNING
        workflow["started_at"] = datetime.now()
        workflow["completed_at"] = None
        workflow["error"] = None
        
        logger.info(f"[OK] Workflow relancé: {item_id}")
        return workflow


# Instance globale du service
workflow_service = WorkflowService()
