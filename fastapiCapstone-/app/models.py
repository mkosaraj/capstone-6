from datetime import datetime
from ipaddress import IPv4Address
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
	model_config = ConfigDict(
		json_schema_extra={
			"examples": [
				{
					"device_id": "router-01",
					"name": "Main router",
					"device_type": "router",
					"ip_address": "192.168.1.10",
					"status": "online",
				}
			]
		}
	)

	device_id: str
	name: str
	device_type: DeviceType
	ip_address: IPv4Address
	status: DeviceStatus = "online"

	@field_validator("name")
	@classmethod
	def name_must_not_be_blank(cls, value: str) -> str:
		name = value.strip()
		if not name:
			raise ValueError("name must not be blank")
		return name


class DeviceResponse(BaseModel):
	device_id: str
	name: str
	device_type: DeviceType
	ip_address: IPv4Address
	status: DeviceStatus


class DeviceSummary(BaseModel):
	total_devices: int
	online_count: int
	offline_count: int
	device_types: list[DeviceType]


class DeviceTypeCount(BaseModel):
	device_type: DeviceType
	count: int


class DeviceStatusCount(BaseModel):
	status: DeviceStatus
	count: int


class DeviceAlertCount(BaseModel):
	device_id: str
	name: str
	device_type: DeviceType
	status: DeviceStatus
	alert_count: int


class PriorityOfflineDevice(BaseModel):
	device_id: str
	name: str
	device_type: DeviceType
	status: DeviceStatus


class LatestDeviceAlert(BaseModel):
	id: int
	device_id: str
	device_name: str | None
	message: str
	timestamp: datetime


class DeviceAnalyticsResponse(BaseModel):
	total_devices: int
	online_devices: int
	offline_devices: int
	devices_by_type: list[DeviceTypeCount]
	devices_by_status: list[DeviceStatusCount]
	total_alerts: int
	alert_counts_by_device: list[DeviceAlertCount]
	repeated_alert_devices: list[DeviceAlertCount]
	latest_alerts: list[LatestDeviceAlert]
	priority_offline_devices: list[PriorityOfflineDevice]


class StatusUpdate(BaseModel):
	model_config = ConfigDict(json_schema_extra={"examples": [{"status": "offline"}]})

	status: DeviceStatus


class AlertResponse(BaseModel):
	device_id: str
	message: str
	timestamp: datetime


class HealthResponse(BaseModel):
	status: Literal["ok"]
