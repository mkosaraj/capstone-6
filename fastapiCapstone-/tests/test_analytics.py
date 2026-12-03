from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app import main as main_module
from app.db.database import Base, get_session
from app.db.models import AlertRow, DeviceRow


@pytest.fixture
def analytics_client(
	tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
	engine = create_engine(
		f"sqlite:///{tmp_path / 'analytics-test.db'}",
		connect_args={"check_same_thread": False},
	)
	Base.metadata.create_all(bind=engine)
	factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
	monkeypatch.setattr(main_module, "engine", engine)

	def override_get_session() -> Iterator[Session]:
		session = factory()
		try:
			yield session
			session.commit()
		except Exception:
			session.rollback()
			raise
		finally:
			session.close()

	main_module.app.dependency_overrides[get_session] = override_get_session
	try:
		with TestClient(main_module.app, raise_server_exceptions=False) as client:
			yield client, factory
	finally:
		main_module.app.dependency_overrides.clear()
		engine.dispose()


def test_analytics_endpoint_handles_empty_database(
	analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
	client, _ = analytics_client

	response = client.get("/analytics/devices")

	assert response.status_code == 200
	assert response.json() == {
		"total_devices": 0,
		"online_devices": 0,
		"offline_devices": 0,
		"devices_by_type": [],
		"devices_by_status": [],
		"total_alerts": 0,
		"alert_counts_by_device": [],
		"repeated_alert_devices": [],
		"latest_alerts": [],
		"priority_offline_devices": [],
	}


def test_analytics_groups_joins_and_ranks_alerts(
	analytics_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
	client, factory = analytics_client
	now = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
	with factory.begin() as session:
		session.add_all(
			[
				DeviceRow(
					device_id="router-online",
					name="Online router",
					device_type="router",
					ip_address="192.168.80.1",
					status="online",
				),
				DeviceRow(
					device_id="router-offline",
					name="Offline router",
					device_type="router",
					ip_address="192.168.80.2",
					status="offline",
				),
				DeviceRow(
					device_id="server-offline",
					name="Offline server",
					device_type="server",
					ip_address="192.168.80.3",
					status="offline",
				),
			]
		)
		session.add_all(
			[
				AlertRow(
					device_id="router-online",
					message="Earlier router alert",
					timestamp=now - timedelta(minutes=5),
				),
				AlertRow(
					device_id="router-online",
					message="Latest router alert",
					timestamp=now,
				),
				AlertRow(
					device_id="router-offline",
					message="Offline router alert",
					timestamp=now - timedelta(minutes=1),
				),
			]
		)

	response = client.get(
		"/analytics/devices", headers={"X-Request-ID": "analytics-test-701"}
	)

	assert response.status_code == 200
	assert response.headers["X-Request-ID"] == "analytics-test-701"
	data = response.json()
	assert data["total_devices"] == 3
	assert data["online_devices"] == 1
	assert data["offline_devices"] == 2
	assert data["devices_by_type"] == [
		{"device_type": "router", "count": 2},
		{"device_type": "server", "count": 1},
	]
	assert data["devices_by_status"] == [
		{"status": "offline", "count": 2},
		{"status": "online", "count": 1},
	]
	assert data["total_alerts"] == 3
	assert [
		(device["device_id"], device["alert_count"])
		for device in data["alert_counts_by_device"]
	] == [("router-offline", 1), ("router-online", 2), ("server-offline", 0)]
	assert [device["device_id"] for device in data["repeated_alert_devices"]] == [
		"router-online"
	]
	assert [
		(alert["device_id"], alert["message"])
		for alert in data["latest_alerts"]
	] == [
		("router-online", "Latest router alert"),
		("router-offline", "Offline router alert"),
	]
	assert [
		device["device_id"] for device in data["priority_offline_devices"]
	] == ["router-offline", "server-offline"]