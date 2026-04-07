"""
Workflows router - API endpoints
"""

from typing import Optional

from fastapi import APIRouter, Query, HTTPException, status

from .schema import WorkflowRequest, WorkflowResponse, WorkflowListResponse
from .service import workflow_service

router = APIRouter(prefix="/api/workflows", tags=["Workflows"])


@router.get("", response_model=WorkflowListResponse)
async def list_workflows(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = Query(None),
):
    """Lister tous les workflows avec pagination"""
    workflows, total = workflow_service.list_workflows(page, page_size)
    
    # Filter by status if provided
    if status:
        workflows = [w for w in workflows if w.get("status") == status]
    
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "workflows": workflows,
    }


@router.post("", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(request: WorkflowRequest):
    """Créer un nouveau workflow"""
    workflow = workflow_service.create_workflow(
        item_id=request.monday_item_id,
        board_id=request.board_id,
        kizeo_form_id=request.kizeo_form_id,
    )
    return workflow


@router.get("/{item_id}", response_model=WorkflowResponse)
async def get_workflow(item_id: str):
    """Récupérer un workflow spécifique"""
    workflow = workflow_service.get_workflow(item_id)
    if not workflow:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow not found: {item_id}",
        )
    return workflow


@router.post("/{item_id}/retry", response_model=WorkflowResponse)
async def retry_workflow(item_id: str):
    """Relancer un workflow échoué"""
    try:
        workflow = workflow_service.retry_workflow(item_id)
        return workflow
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(item_id: str):
    """Supprimer un workflow"""
    success = workflow_service.delete_workflow(item_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow not found: {item_id}",
        )
