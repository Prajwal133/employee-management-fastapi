from fastapi import APIRouter, Depends, HTTPException, Response, status

from ..database import get_db
from ..models import Employee
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status
)

from ..schemas import (
    BulkCreateResponse,
    DeleteAllResponse,
    DesignationUpdate,
    EmployeeCountResponse,
    EmployeeCreate,
    EmployeeResponse,
    EmployeeStatisticsResponse,
    EmployeeUpdate,
    SalaryUpdate
)

from ..employee_index_service import (
    remove_employee_from_chroma,
    sync_employee_to_chroma,
)


router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)

@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED
)


def create_employee(
    data: EmployeeCreate,
    db: Session = Depends(get_db)
):
    employee = Employee(**data.model_dump())

    db.add(employee)
    
    db.commit()
    db.refresh(employee)

    try:
        sync_employee_to_chroma(employee)
    except Exception as error:
        print(f"Warning: Chroma sync failed on create for ID {employee.id}: {error}")

    return employee

@router.get("", response_model=list[EmployeeResponse])
def get_all_employees(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    statement = select(Employee).offset(skip).limit(limit)
    employees = db.scalars(statement).all()

    return employees

@router.get(
    "/search",
    response_model=list[EmployeeResponse]
)
def search_employees_by_name(
    name: str = Query(
        min_length=1,
        description="Full or partial employee name"
    ),
    db: Session = Depends(get_db)
):
    statement = (
        select(Employee)
        .where(Employee.name.ilike(f"%{name}%"))
        .order_by(Employee.name)
    )

    employees = db.scalars(statement).all()

    return employees

@router.get(
    "/designation/{designation}",
    response_model=list[EmployeeResponse]
)
def get_employees_by_designation(
    designation: str,
    db: Session = Depends(get_db)
):
    statement = (
        select(Employee)
        .where(
            func.lower(Employee.designation)
            == designation.lower()
        )
        .order_by(Employee.name)
    )

    employees = db.scalars(statement).all()

    return employees

@router.get(
    "/salary-range",
    response_model=list[EmployeeResponse]
)
def get_employees_by_salary_range(
    minimum_salary: float = Query(default=0, ge=0),
    maximum_salary: float = Query(default=100000000, gt=0),
    db: Session = Depends(get_db)
):
    if minimum_salary > maximum_salary:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum salary cannot be greater than maximum salary"
        )

    statement = (
        select(Employee)
        .where(
            Employee.salary.between(
                minimum_salary,
                maximum_salary
            )
        )
        .order_by(Employee.salary)
    )

    employees = db.scalars(statement).all()

    return employees


@router.get(
    "/count",
    response_model=EmployeeCountResponse
)
def get_employee_count(
    db: Session = Depends(get_db)
):
    statement = select(func.count(Employee.id))

    total = db.scalar(statement)

    return {
        "total_employees": total
    }

@router.get(
    "/statistics",
    response_model=EmployeeStatisticsResponse
)
def get_employee_statistics(
    db: Session = Depends(get_db)
):
    statement = select(
        func.count(Employee.id),
        func.min(Employee.salary),
        func.max(Employee.salary),
        func.avg(Employee.salary)
    )

    result = db.execute(statement).one()

    total_employees = result[0]
    minimum_salary = result[1]
    maximum_salary = result[2]
    average_salary = result[3]

    if total_employees == 0:
        return {
            "total_employees": 0,
            "minimum_salary": 0,
            "maximum_salary": 0,
            "average_salary": 0
        }

    return {
        "total_employees": total_employees,
        "minimum_salary": round(minimum_salary, 2),
        "maximum_salary": round(maximum_salary, 2),
        "average_salary": round(average_salary, 2)
    }

@router.post(
    "/bulk",
    response_model=BulkCreateResponse,
    status_code=status.HTTP_201_CREATED
)
def create_multiple_employees(
    employees_data: list[EmployeeCreate],
    db: Session = Depends(get_db)
):
    if len(employees_data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one employee is required"
        )

    if len(employees_data) > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A maximum of 100 employees can be created at once"
        )

    employees = [
        Employee(**employee_data.model_dump())
        for employee_data in employees_data
    ]

    db.add_all(employees)
    db.commit()
    for emp in created_employees:
        db.refresh(emp)
    try:
        sync_employee_to_chroma(emp)
    except Exception as error:
        print(f"Warning: Chroma bulk sync failed for ID {emp.id}: {error}")

    for employee in employees:
        db.refresh(employee)

    return {
        "message": "Employees created successfully",
        "employees_created": len(employees),
        "employees": employees
    }


@router.delete(
    "",
    response_model=DeleteAllResponse
)
def delete_all_employees(
    confirm: bool = Query(
        default=False,
        description="Set to true to confirm deletion"
    ),
    db: Session = Depends(get_db)
):
    if confirm is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Set confirm=true to delete all employees"
        )

    total_before_delete = db.scalar(
        select(func.count(Employee.id))
    )

    db.execute(delete(Employee))
    db.commit()

    return {
        "message": "All employees deleted successfully",
        "employees_deleted": total_before_delete
    }

@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse
)
def get_employee_by_id(
    employee_id: int,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    return employee
@router.put(
    "/{employee_id}",
    response_model=EmployeeResponse
)
def replace_employee(
    employee_id: int,
    data: EmployeeCreate,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    for field, value in data.model_dump().items():
        setattr(employee, field, value)

    db.commit()
    db.refresh(employee)

    return employee

@router.patch(
    "/{employee_id}",
    response_model=EmployeeResponse
)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    update_data = data.model_dump(exclude_unset=True)

    if len(update_data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update"
        )

    for field, value in update_data.items():
        setattr(employee, field, value)

    db.commit()
    db.refresh(employee)
    try:
        sync_employee_to_chroma(employee)
    except Exception as error:
        print(f"Warning: Chroma sync failed on update for ID {employee.id}: {error}")

    return employee

@router.patch(
    "/{employee_id}/salary",
    response_model=EmployeeResponse
)
def update_employee_salary(
    employee_id: int,
    data: SalaryUpdate,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    employee.salary = data.salary

    db.commit()
    db.refresh(employee)

    return employee

@router.patch(
    "/{employee_id}/designation",
    response_model=EmployeeResponse
)
def update_employee_designation(
    employee_id: int,
    data: DesignationUpdate,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    employee.designation = data.designation

    db.commit()
    db.refresh(employee)

    return employee


@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db)
):
    employee = db.get(Employee, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    db.delete(employee)
    db.commit()
    try:
        remove_employee_from_chroma(employee_id)
    except Exception as error:
        print(f"Warning: Chroma delete failed for ID {employee_id}: {error}")

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )
