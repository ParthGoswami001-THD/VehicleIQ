from __future__ import annotations

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


class VehicleIQError(Exception):
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class NotFoundError(VehicleIQError):
    status_code = status.HTTP_404_NOT_FOUND
    detail = "Resource not found"


class ForbiddenError(VehicleIQError):
    status_code = status.HTTP_403_FORBIDDEN
    detail = "Access denied"


class ConflictError(VehicleIQError):
    status_code = status.HTTP_409_CONFLICT
    detail = "Resource already exists"


class UnprocessableError(VehicleIQError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    detail = "Unprocessable entity"


async def vehicleiq_exception_handler(request: Request, exc: VehicleIQError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "request_id": getattr(request.state, "request_id", None)},
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected error occurred",
            "request_id": getattr(request.state, "request_id", None),
        },
    )
