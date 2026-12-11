from pydantic import BaseModel, ConfigDict, Field


# Common fields shared by create and response schemas
class EmployeeBase(BaseModel):
    name: str = Field(
        min_length=2,
        max_length=100
    )

    age: int = Field(
        ge=18,
        le=100
    )

    designation: str = Field(
        min_length=2,
        max_length=100
    )

    salary: float = Field(
        gt=0
    )


# Used when creating an employee
class EmployeeCreate(EmployeeBase):
    pass


# Used for partial employee update
class EmployeeUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    age: int | None = Field(
        default=None,
        ge=18,
        le=100
    )

    designation: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    salary: float | None = Field(
        default=None,
        gt=0
    )


# Used when only salary needs to be updated
class SalaryUpdate(BaseModel):
    salary: float = Field(gt=0)


# Used when only designation needs to be updated
class DesignationUpdate(BaseModel):
    designation: str = Field(
        min_length=2,
        max_length=100
    )


# Used while returning employee data
class EmployeeResponse(EmployeeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


# Used for employee count output
class EmployeeCountResponse(BaseModel):
    total_employees: int


# Used for salary statistics
class EmployeeStatisticsResponse(BaseModel):
    total_employees: int
    minimum_salary: float
    maximum_salary: float
    average_salary: float


# Used after bulk employee creation
class BulkCreateResponse(BaseModel):
    message: str
    employees_created: int
    employees: list[EmployeeResponse]


# Used after deleting all employees
class DeleteAllResponse(BaseModel):
    message: str
    employees_deleted: int


# ---------------------------------------------------------
# CHATBOT SCHEMAS
# ---------------------------------------------------------

class ChatRequest(BaseModel):
    prompt: str = Field(
        min_length=1,
        max_length=4000,
        description=(
            "Question entered by the user"
        )
    )

    use_database: bool = Field(
        default=True,
        description=(
            "Whether read-only employee database "
            "context should be retrieved"
        )
    )

class ChatResponse(BaseModel):
    success: bool
    answer: str
    model: str
    grounded: bool = False
    retrieval_type: str | None = None
    selected_agent: str | None = None
    database_changed: bool = False
    executed_tools: list[str] = Field(
        default_factory=list
    )