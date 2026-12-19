"""HTTP routes for the employee resource.

The router only deals with HTTP. Business rules live in the service layer.
"""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from AllMethods.app.config import DatabaseSettings
from AllMethods.app.database.connection import Database
from AllMethods.app.models.employee_model import Employee, EmployeeUpdate
from AllMethods.app.repositories.employee_repository import EmployeeRepository
from AllMethods.app.service.employees_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["Employees"])

# Methods supported by each URL, as reported by OPTIONS.
COLLECTION_METHODS = "GET, HEAD, POST, OPTIONS"
ITEM_METHODS = "GET, HEAD, PUT, PATCH, DELETE, OPTIONS"

# Extra responses, so they appear in the /docs page.
NOT_FOUND: dict[int | str, dict[str, Any]] = {
    404: {"description": "Employee not found"}
}


@lru_cache
def get_employee_service() -> EmployeeService:
    """Provide one shared service, created the first time it is needed."""
    return EmployeeService(EmployeeRepository(Database(DatabaseSettings.from_env())))


# Injected into each route, which also lets tests swap in a different service.
ServiceDep = Annotated[EmployeeService, Depends(get_employee_service)]


@router.get("", response_model=list[Employee], summary="List employees")
@router.head("", include_in_schema=False)
def list_employees(
    service: ServiceDep,
    response: Response,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
):
    """Return one page of employees. The full count is in X-Total-Count."""
    employees, total = service.get_page(offset, limit)
    response.headers["X-Total-Count"] = str(total)
    return employees


@router.post(
    "",
    response_model=Employee,
    status_code=status.HTTP_201_CREATED,
    summary="Create an employee",
    responses={409: {"description": "Employee already exists"}},
)
def create_employee(employee: Employee, service: ServiceDep, response: Response):
    created = service.create(employee)
    # Tell the client where to find the new resource.
    response.headers["Location"] = f"{router.prefix}/{created.emp_no}"
    return created


@router.options("", status_code=status.HTTP_204_NO_CONTENT, summary="Supported methods")
def collection_options():
    return Response(
        status_code=status.HTTP_204_NO_CONTENT, headers={"Allow": COLLECTION_METHODS}
    )


@router.get(
    "/{emp_no}",
    response_model=Employee,
    summary="Get an employee",
    responses=NOT_FOUND,
)
@router.head("/{emp_no}", include_in_schema=False)
def get_employee(emp_no: int, service: ServiceDep):
    return service.get_by_id(emp_no)


@router.put(
    "/{emp_no}",
    response_model=Employee,
    summary="Replace an employee",
    responses={**NOT_FOUND, 400: {"description": "emp_no in body and URL differ"}},
)
def replace_employee(emp_no: int, employee: Employee, service: ServiceDep):
    if employee.emp_no != emp_no:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The emp_no in the body must match the emp_no in the URL",
        )
    return service.replace(emp_no, employee)


@router.patch(
    "/{emp_no}",
    response_model=Employee,
    summary="Partially update an employee",
    responses=NOT_FOUND,
)
def update_employee(emp_no: int, changes: EmployeeUpdate, service: ServiceDep):
    return service.update(emp_no, changes)


@router.delete(
    "/{emp_no}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an employee",
    responses=NOT_FOUND,
)
def delete_employee(emp_no: int, service: ServiceDep):
    service.delete(emp_no)


@router.options(
    "/{emp_no}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supported methods for one employee",
)
def item_options(emp_no: int):
    return Response(
        status_code=status.HTTP_204_NO_CONTENT, headers={"Allow": ITEM_METHODS}
    )
