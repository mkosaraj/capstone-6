from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from scripts.seed_devices import DEMO_DEVICES, seed_devices


@pytest.fixture
def session_factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
	engine = create_engine(f"sqlite:///{tmp_path / 'seed-test.db'}")
	Base.metadata.create_all(bind=engine)
	factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
	yield factory
	engine.dispose()


def test_seed_is_idempotent_and_preserves_unrelated_devices(
	session_factory: sessionmaker[Session],
) -> None:
	with session_factory.begin() as session:
		session.add(
			DeviceRow(
				device_id="unrelated-device",
				name="Existing production router",
				device_type="router",
				ip_address="192.168.50.10",
				status="online",
			)
		)

	assert len(DEMO_DEVICES) == 15
	assert [
		(device["name"], device["device_type"], device["ip_address"], device["status"])
		for device in DEMO_DEVICES
	] == [
		("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
		("Branch-Router-02", "router", "192.168.60.12", "offline"),
		("Office-Router-03", "router", "192.168.60.13", "online"),
		("Edge-Router-04", "router", "192.168.60.14", "online"),
		("Lab-Router-05", "router", "192.168.60.15", "offline"),
		("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
		("Floor-Switch-02", "switch", "10.20.60.22", "online"),
		("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
		("Lab-Switch-04", "switch", "10.20.60.24", "online"),
		("Access-Switch-05", "switch", "10.20.60.25", "online"),
		("App-Server-01", "server", "172.16.60.31", "online"),
		("Database-Server-02", "server", "172.16.60.32", "online"),
		("Backup-Server-03", "server", "172.16.60.33", "offline"),
		("File-Server-04", "server", "172.16.60.34", "online"),
		("Monitoring-Server-05", "server", "172.16.60.35", "online"),
	]
	assert seed_devices(session_factory) == (15, 0)
	assert seed_devices(session_factory) == (0, 15)

	with session_factory() as session:
		devices = session.scalars(select(DeviceRow)).all()
		assert len(devices) == 16
		unrelated = session.get(DeviceRow, "unrelated-device")
		assert unrelated is not None
		assert unrelated.name == "Existing production router"
		assert unrelated.ip_address == "192.168.50.10"