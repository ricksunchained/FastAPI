"""Data models for the employee resource."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Gender = Literal["M", "F"]


class Employee(BaseModel):
    """A complete employee record.

    Dates are not strict, because JSON can only send them as "YYYY-MM-DD" text.
    """

    emp_no: int = Field(..., strict=True, gt=0)
    birth_date: date
    first_name: str = Field(..., strict=True, min_length=1, max_length=14)
    last_name: str = Field(..., strict=True, min_length=1, max_length=16)
    gender: Gender
    hire_date: date


class EmployeeUpdate(BaseModel):
    """Fields that may be changed by a partial update (PATCH).

    Every field is optional, and emp_no cannot be changed.
    """

    # Reject unknown fields, so a typo is not silently ignored.
    model_config = ConfigDict(extra="forbid")

    birth_date: date | None = None
    first_name: str | None = Field(None, strict=True, min_length=1, max_length=14)
    last_name: str | None = Field(None, strict=True, min_length=1, max_length=16)
    gender: Gender | None = None
    hire_date: date | None = None
