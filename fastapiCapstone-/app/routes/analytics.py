from fastapi import APIRouter, Depends

from app.dependencies import get_analytics_service
from app.models import DeviceAnalyticsResponse
from app.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=DeviceAnalyticsResponse)
def get_device_analytics(
	service: AnalyticsService = Depends(get_analytics_service),
) -> DeviceAnalyticsResponse:
	return service.get_device_analytics()