from pathlib import Path
import sys

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

if __package__ in (None, ""):
	sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow


DEMO_DEVICES = (
	{
		"device_id": "cisco-core-router-01",
		"name": "Cisco-Core-Router-01",
		"device_type": "router",
		"ip_address": "192.168.60.11",
		"status": "online",
	},
	{
		"device_id": "branch-router-02",
		"name": "Branch-Router-02",
		"device_type": "router",
		"ip_address": "192.168.60.12",
		"status": "offline",
	},
	{
		"device_id": "office-router-03",
		"name": "Office-Router-03",
		"device_type": "router",
		"ip_address": "192.168.60.13",
		"status": "online",
	},
	{
		"device_id": "edge-router-04",
		"name": "Edge-Router-04",
		"device_type": "router",
		"ip_address": "192.168.60.14",
		"status": "online",
	},
	{
		"device_id": "lab-router-05",
		"name": "Lab-Router-05",
		"device_type": "router",
		"ip_address": "192.168.60.15",
		"status": "offline",
	},
	{
		"device_id": "cisco-edge-switch-01",
		"name": "Cisco-Edge-Switch-01",
		"device_type": "switch",
		"ip_address": "10.20.60.21",
		"status": "online",
	},
	{
		"device_id": "floor-switch-02",
		"name": "Floor-Switch-02",
		"device_type": "switch",
		"ip_address": "10.20.60.22",
		"status": "online",
	},
	{
		"device_id": "branch-switch-03",
		"name": "Branch-Switch-03",
		"device_type": "switch",
		"ip_address": "10.20.60.23",
		"status": "offline",
	},
	{
		"device_id": "lab-switch-04",
		"name": "Lab-Switch-04",
		"device_type": "switch",
		"ip_address": "10.20.60.24",
		"status": "online",
	},
	{
		"device_id": "access-switch-05",
		"name": "Access-Switch-05",
		"device_type": "switch",
		"ip_address": "10.20.60.25",
		"status": "online",
	},
	{
		"device_id": "app-server-01",
		"name": "App-Server-01",
		"device_type": "server",
		"ip_address": "172.16.60.31",
		"status": "online",
	},
	{
		"device_id": "database-server-02",
		"name": "Database-Server-02",
		"device_type": "server",
		"ip_address": "172.16.60.32",
		"status": "online",
	},
	{
		"device_id": "backup-server-03",
		"name": "Backup-Server-03",
		"device_type": "server",
		"ip_address": "172.16.60.33",
		"status": "offline",
	},
	{
		"device_id": "file-server-04",
		"name": "File-Server-04",
		"device_type": "server",
		"ip_address": "172.16.60.34",
		"status": "online",
	},
	{
		"device_id": "monitoring-server-05",
		"name": "Monitoring-Server-05",
		"device_type": "server",
		"ip_address": "172.16.60.35",
		"status": "online",
	},
)


def seed_devices(
	session_factory: sessionmaker[Session] = SessionLocal,
) -> tuple[int, int]:
	inserted = 0
	skipped = 0

	with session_factory.begin() as session:
		for device in DEMO_DEVICES:
			existing = session.scalar(
				select(DeviceRow).where(
					or_(
						DeviceRow.device_id == device["device_id"],
						DeviceRow.name == device["name"],
						DeviceRow.ip_address == device["ip_address"],
					)
				)
			)
			if existing is not None:
				skipped += 1
				continue

			session.add(DeviceRow(**device))
			inserted += 1

	return inserted, skipped


def main() -> None:
	Base.metadata.create_all(bind=engine)
	inserted, skipped = seed_devices()
	print(f"Seed complete: {inserted} inserted, {skipped} skipped.")


if __name__ == "__main__":
	main()