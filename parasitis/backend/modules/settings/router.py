"""
Settings router - API endpoints
"""

from fastapi import APIRouter, HTTPException, status

from .schema import (
    SettingsResponse,
    ServiceTestResponse,
    ProjectsStatusResponse,
    ProjectLaunchResponse,
)
from .service import settings_service

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("", response_model=SettingsResponse)
async def get_settings():
    """Récupérer les paramètres actuels"""
    settings = settings_service.get_settings()
    return settings


@router.get("/projects/status", response_model=ProjectsStatusResponse)
async def get_projects_status():
    """Récupérer le statut des projets"""
    return settings_service.get_projects_status()


@router.post("/projects/{project_key}/launch", response_model=ProjectLaunchResponse)
async def launch_project(project_key: str):
    """Lancer un projet"""
    try:
        project = settings_service.launch_project(project_key)
        return {
            "success": True,
            "project": project,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/test/{service_name}", response_model=ServiceTestResponse)
async def test_service(service_name: str):
    """Tester une service externe"""
    valid_services = ["monday", "kizeo", "Certigna", "dropbox", "qrcode", "fidealis"]
    
    if service_name not in valid_services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid service. Must be one of: {', '.join(valid_services)}",
        )
    
    result = await settings_service.test_service(service_name)
    return result
