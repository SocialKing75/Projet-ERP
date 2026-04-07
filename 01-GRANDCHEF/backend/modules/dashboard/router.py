"""
Dashboard router - API endpoints
"""

from fastapi import APIRouter, Query

from .schema import DashboardStatsResponse, DashboardTimelineResponse
from .service import dashboard_service

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_stats():
    """Récupérer les statistiques du dashboard"""
    stats = dashboard_service.get_stats()
    return stats


@router.get("/timeline", response_model=DashboardTimelineResponse)
async def get_timeline(limit: int = Query(20, ge=1, le=100)):
    """Récupérer la timeline des événements"""
    events = dashboard_service.get_timeline(limit)
    return {
        "events": events,
        "total": len(events),
    }
