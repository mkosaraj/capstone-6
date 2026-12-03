from contextlib import asynccontextmanager
import re
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import structlog
from fastapi.responses import JSONResponse, PlainTextResponse

from app.db.database import Base, engine
from app.db.models import AlertRow, DeviceRow
from app.logging_config import configure_logging
from app.routes.analytics import router as analytics_router
from app.routes.alerts import router as alerts_router
from app.routes.devices import router as devices_router
from app.routes.health import router as health_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


logger = structlog.get_logger(__name__)
REQUEST_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,64}\Z")


@asynccontextmanager
async def lifespan(_: FastAPI):
	configure_logging()
	Base.metadata.create_all(bind=engine)
	yield


app = FastAPI(
	title="Device API",
	lifespan=lifespan,
)

app.add_middleware(
	CORSMiddleware,
	allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
	allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
	allow_headers=["Content-Type", "X-Request-ID"],
	expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_tracing_middleware(request: Request, call_next):
	structlog.contextvars.clear_contextvars()
	client_request_id = request.headers.get("X-Request-ID", "")
	request_id = (
		client_request_id
		if REQUEST_ID_PATTERN.fullmatch(client_request_id)
		else uuid4().hex
	)
	request.state.request_id = request_id
	structlog.contextvars.bind_contextvars(request_id=request_id)
	started_at = time.perf_counter()
	status_code = 500

	try:
		response = await call_next(request)
		status_code = response.status_code
		response.headers["X-Request-ID"] = request_id
		return response
	except Exception as error:
		logger.exception("request_failed", error_type=type(error).__name__)
		raise
	finally:
		route = request.scope.get("route")
		logger.info(
			"request_completed",
			method=request.method,
			path=getattr(route, "path", request.url.path),
			status_code=status_code,
			duration_ms=round((time.perf_counter() - started_at) * 1000, 3),
		)
		structlog.contextvars.clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(
	request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
	logger.warning(
		"device_already_exists",
		error_type=type(error).__name__,
		device_id=error.device_id,
	)
	return JSONResponse(status_code=409, content={"detail": str(error)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(
	request: Request, error: DeviceNotFoundError
) -> JSONResponse:
	logger.warning(
		"device_not_found",
		error_type=type(error).__name__,
		device_id=error.device_id,
	)
	return JSONResponse(status_code=404, content={"detail": str(error)})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception) -> PlainTextResponse:
	request_id = getattr(request.state, "request_id", None)
	headers = {"X-Request-ID": request_id} if request_id else {}
	return PlainTextResponse(
		"Internal Server Error", status_code=500, headers=headers
	)


app.include_router(devices_router)
app.include_router(alerts_router)
app.include_router(health_router)
app.include_router(analytics_router)
