from app.models import DeviceAnalyticsResponse
from app.repositories.contracts import AnalyticsRepository


class AnalyticsService:
	def __init__(self, repository: AnalyticsRepository) -> None:
		self._repository = repository

	def get_device_analytics(self) -> DeviceAnalyticsResponse:
		return self._repository.get_device_analytics()