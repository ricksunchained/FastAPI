"""Application entry point for the Employee API."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from AllMethods.app.router import employee_router
from AllMethods.app.exceptions import (
    DatabaseError,
    EmployeeAlreadyExistsError,
    EmployeeNotFoundError,
)

# Logging is configured once, at the application's entry point.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

app = FastAPI(title="Employee API", version="1.0.0")
app.include_router(employee_router.router)


# Translate service errors into HTTP responses in one place.
@app.exception_handler(EmployeeNotFoundError)
def handle_not_found(request: Request, error: EmployeeNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(error)})


@app.exception_handler(EmployeeAlreadyExistsError)
def handle_conflict(request: Request, error: EmployeeAlreadyExistsError) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(error)})


@app.exception_handler(DatabaseError)
def handle_database_error(request: Request, error: DatabaseError) -> JSONResponse:
    # The real cause is already logged; clients only learn the service is unavailable.
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "The database is unavailable. Please try again later."},
    )
