from sqlalchemy import and_, case, desc, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
	DeviceAlertCount,
	DeviceAnalyticsResponse,
	DeviceStatusCount,
	DeviceTypeCount,
	LatestDeviceAlert,
	PriorityOfflineDevice,
)


class SQLAlchemyAnalyticsRepository:
	def __init__(self, session: Session) -> None:
		self._session = session

	def get_device_analytics(self) -> DeviceAnalyticsResponse:
		totals = self._session.execute(
			select(
				func.count(DeviceRow.device_id),
				func.coalesce(
					func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0
				),
				func.coalesce(
					func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0
				),
			)
		).one()

		devices_by_type = [
			DeviceTypeCount(device_type=device_type, count=count)
			for device_type, count in self._session.execute(
				select(DeviceRow.device_type, func.count())
				.group_by(DeviceRow.device_type)
				.order_by(DeviceRow.device_type)
			)
		]
		devices_by_status = [
			DeviceStatusCount(status=status, count=count)
			for status, count in self._session.execute(
				select(DeviceRow.status, func.count())
				.group_by(DeviceRow.status)
				.order_by(DeviceRow.status)
			)
		]

		alert_count = func.count(AlertRow.id)
		alert_counts_query = (
			select(
				DeviceRow.device_id,
				DeviceRow.name,
				DeviceRow.device_type,
				DeviceRow.status,
				alert_count.label("alert_count"),
			)
			.outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
			.group_by(
				DeviceRow.device_id,
				DeviceRow.name,
				DeviceRow.device_type,
				DeviceRow.status,
			)
		)
		alert_counts = [
			DeviceAlertCount.model_validate(row._mapping)
			for row in self._session.execute(
				alert_counts_query.order_by(DeviceRow.device_id)
			)
		]
		repeated_alerts = [
			DeviceAlertCount.model_validate(row._mapping)
			for row in self._session.execute(
				alert_counts_query
				.having(alert_count >= 2)
				.order_by(desc(alert_count), DeviceRow.device_id)
			)
		]

		ranked_alerts = (
			select(
				AlertRow.id.label("id"),
				AlertRow.device_id.label("device_id"),
				AlertRow.message.label("message"),
				AlertRow.timestamp.label("timestamp"),
				func.row_number()
				.over(
					partition_by=AlertRow.device_id,
					order_by=(desc(AlertRow.timestamp), desc(AlertRow.id)),
				)
				.label("alert_rank"),
			)
			.subquery()
		)
		latest_alerts = [
			LatestDeviceAlert.model_validate(row._mapping)
			for row in self._session.execute(
				select(
					ranked_alerts.c.id,
					ranked_alerts.c.device_id,
					DeviceRow.name.label("device_name"),
					ranked_alerts.c.message,
					ranked_alerts.c.timestamp,
				)
				.select_from(ranked_alerts)
				.outerjoin(
					DeviceRow,
					DeviceRow.device_id == ranked_alerts.c.device_id,
				)
				.where(ranked_alerts.c.alert_rank == 1)
				.order_by(
					desc(ranked_alerts.c.timestamp),
					desc(ranked_alerts.c.id),
				)
				.limit(10)
			)
		]

		priority_offline_devices = [
			PriorityOfflineDevice.model_validate(row._mapping)
			for row in self._session.execute(
				select(
					DeviceRow.device_id,
					DeviceRow.name,
					DeviceRow.device_type,
					DeviceRow.status,
				)
				.where(
					and_(
						DeviceRow.status == "offline",
						or_(
							DeviceRow.device_type == "router",
							DeviceRow.device_type == "server",
						),
					)
				)
				.order_by(DeviceRow.device_id)
			)
		]

		return DeviceAnalyticsResponse(
			total_devices=totals[0],
			online_devices=totals[1],
			offline_devices=totals[2],
			devices_by_type=devices_by_type,
			devices_by_status=devices_by_status,
			total_alerts=self._session.scalar(select(func.count(AlertRow.id))) or 0,
			alert_counts_by_device=alert_counts,
			repeated_alert_devices=repeated_alerts,
			latest_alerts=latest_alerts,
			priority_offline_devices=priority_offline_devices,
		)