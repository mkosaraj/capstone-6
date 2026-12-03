# Device API

A small modular FastAPI service for registering and managing network devices. Routes handle HTTP requests, the service layer applies device rules, the repository stores records in SQLite, and the events module creates alerts when a device goes offline.

Device and alert data is stored in `netpulse.db` in the application directory and persists across server restarts, regardless of the server's working directory. A status change and its offline alert are committed or rolled back together.

## Architecture

NetPulse is one deployable modular monolith: one FastAPI application runs under Uvicorn, while packages separate HTTP routes, domain rules, storage and alert events. Routes expose HTTP contracts, `DeviceService` enforces business rules, repositories own persistence, and `events.py` creates transition alerts. The in-memory repository remains available for isolated Hands-on 2 tests; the running Hands-on 3 app uses SQLite, intentionally replacing the earlier reset-on-restart behavior.

FastAPI generates `/openapi.json` from registered routes and their Pydantic request and response models. Swagger UI at `/docs` renders that OpenAPI schema and provides interactive requests.

## Setup

From the project root, create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

Start the development server from the project root:

```bash
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for the interactive Swagger UI. The generated OpenAPI document is at [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json).

Run the standalone asynchronous probe timing demo from the project root (no database or API server required):

```bash
python -m examples.async_probe_demo
```

Run the SQLite CRUD demonstration using a temporary database (it does not touch `netpulse.db`):

```bash
python -m examples.sqlite_crud_demo
```

## Runtime

Uvicorn is the ASGI server that runs the FastAPI ASGI application. ASGI supports asynchronous endpoints such as the simulated probe, unlike the older synchronous WSGI interface. The probe route performs a synchronous SQLAlchemy lookup inside its async handler; this is a small-lab trade-off. For production, keep synchronous database work in a synchronous route/dependency or use an async SQLAlchemy driver and session.

## Logging and request tracing

Application logs are JSON records configured once at startup. Every HTTP response includes an `X-Request-ID`; a safe client value of 1-64 letters, digits, underscores or hyphens is retained, and other values are replaced with a generated ID. The same `request_id` appears in business events and `request_completed`; it identifies one HTTP request, while `device_id` identifies the device across requests.

For example, a status transition produces events with fields such as `event`, `level`, `timestamp`, `request_id` and `device_id`. `request_completed` also includes the HTTP method, route template, status code and duration in milliseconds. INFO records successful workflow events, WARNING records handled 404/409 domain errors, and ERROR records unexpected exceptions with a stack trace. Uvicorn startup and access logs remain in their normal format.

Logging masks values for exact case-insensitive field names `password`, `token`, `api_key`, `authorization` and `secret`. This is a last-resort safety net only: do not log request bodies, personal data or nested sensitive structures, and do not put credentials, connection URLs or raw exception messages in explicit log fields.

## Endpoints

- `POST /devices` registers a device and returns `201`.
- `GET /devices` lists registered devices.
- `GET /devices/summary` returns device totals, status counts, and sorted unique device types.
- `GET /devices/{device_id}` retrieves a device.
- `GET /devices/{device_id}/probe` returns a simulated reachability result without changing device state.
- `PATCH /devices/{device_id}/status` updates a device to `online` or `offline`.
- `GET /alerts` lists offline alerts. An alert is created when an existing device changes from `online` to `offline`.
- `GET /health` returns `{"status":"ok"}`.

`POST /devices` requires `device_id`, `name`, `device_type`, and `ip_address`. Names are trimmed and cannot be blank; device types are `router`, `switch`, or `server`; IP addresses must be IPv4. `status` defaults to `online` when omitted. For local React/Vite development, browser requests from `http://localhost:5173` and `http://127.0.0.1:5173` are allowed, and `X-Request-ID` is exposed to the frontend.

## Tests

Run the service tests from the repository root:

```bash
python -m pytest -q
```
