// The frontend and backend use the same FastAPI server.
const API_BASE_URL = "";

const notification = document.getElementById("notification");
const apiResponse = document.getElementById("api-response");

const employeeTableBody = document.getElementById(
    "employee-table-body"
);

const searchTableBody = document.getElementById(
    "search-table-body"
);


// =========================================================
// COMMON API REQUEST FUNCTION
// =========================================================

async function apiRequest(
    endpoint,
    method = "GET",
    requestBody = null
) {
    const options = {
        method: method,
        headers: {}
    };

    if (requestBody !== null) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(requestBody);
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            options
        );

        let data = null;

        if (response.status !== 204) {
            data = await response.json();
        }

        if (!response.ok) {
            let errorMessage = "The request failed.";

            if (data && data.detail) {
                if (typeof data.detail === "string") {
                    errorMessage = data.detail;
                } else {
                    errorMessage = JSON.stringify(
                        data.detail,
                        null,
                        2
                    );
                }
            }

            throw new Error(errorMessage);
        }

        showApiResponse(
            data ?? {
                message: "Operation completed successfully"
            }
        );

        return data;

    } catch (error) {
        showNotification(error.message, "error");

        showApiResponse({
            error: error.message,
            endpoint: endpoint,
            method: method
        });

        throw error;
    }
}


// =========================================================
// NAVIGATION
// =========================================================

function showSection(sectionId) {
    const sections = document.querySelectorAll(".page-section");

    sections.forEach(section => {
        section.classList.add("hidden");
    });

    document
        .getElementById(sectionId)
        .classList
        .remove("hidden");

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


// =========================================================
// NOTIFICATION AND RESPONSE FUNCTIONS
// =========================================================

function showNotification(message, type) {
    notification.textContent = message;
    notification.className = `notification ${type}`;

    window.clearTimeout(showNotification.timeoutId);

    showNotification.timeoutId = window.setTimeout(() => {
        notification.className = "notification";
        notification.textContent = "";
    }, 5000);
}


function showApiResponse(data) {
    apiResponse.textContent = JSON.stringify(data, null, 2);
}


function clearApiResponse() {
    apiResponse.textContent = "No request sent yet.";
}


// =========================================================
// HELPER FUNCTIONS
// =========================================================

function formatSalary(salary) {
    return Number(salary).toLocaleString("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    });
}


function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value ?? "";
    return element.innerHTML;
}


function normalizeEmployees(data) {
    if (Array.isArray(data)) {
        return data;
    }

    if (data) {
        return [data];
    }

    return [];
}


// =========================================================
// DISPLAY EMPLOYEES IN A TABLE
// =========================================================

function displayEmployees(employees, targetBody) {
    employees = normalizeEmployees(employees);

    if (employees.length === 0) {
        targetBody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-table-message">
                    No employees found.
                </td>
            </tr>
        `;

        return;
    }

    targetBody.innerHTML = employees
        .map(employee => `
            <tr>
                <td>${employee.id}</td>

                <td>
                    ${escapeHtml(employee.name)}
                </td>

                <td>${employee.age}</td>

                <td>
                    ${escapeHtml(employee.designation)}
                </td>

                <td>
                    ${formatSalary(employee.salary)}
                </td>

                <td>
                    <button
                        class="action-button edit-button"
                        onclick="prepareEmployeeForUpdate(
                            ${employee.id}
                        )"
                    >
                        Edit
                    </button>

                    <button
                        class="action-button danger-button"
                        onclick="deleteEmployee(${employee.id})"
                    >
                        Delete
                    </button>
                </td>
            </tr>
        `)
        .join("");
}


// =========================================================
// CHECK FASTAPI CONNECTION
// =========================================================

async function checkApiStatus() {
    const statusBox = document.getElementById("api-status");

    try {
        const response = await fetch("/");

        if (!response.ok) {
            throw new Error("API unavailable");
        }

        const data = await response.json();

        statusBox.textContent = "API Online";
        statusBox.className = "api-status online";

        showApiResponse(data);

    } catch (error) {
        statusBox.textContent = "API Offline";
        statusBox.className = "api-status offline";
    }
}


// =========================================================
// 1. CREATE EMPLOYEE
// POST /employees
// =========================================================

document
    .getElementById("create-form")
    .addEventListener("submit", async event => {
        event.preventDefault();

        const employeeData = {
            name: document
                .getElementById("create-name")
                .value
                .trim(),

            age: Number(
                document
                    .getElementById("create-age")
                    .value
            ),

            designation: document
                .getElementById("create-designation")
                .value
                .trim(),

            salary: Number(
                document
                    .getElementById("create-salary")
                    .value
            )
        };

        try {
            const employee = await apiRequest(
                "/employees",
                "POST",
                employeeData
            );

            showNotification(
                `Employee ${employee.name} created successfully.`,
                "success"
            );

            event.target.reset();

            await refreshDashboard();

        } catch (error) {
            console.error(error);
        }
    });


// =========================================================
// 2. GET ALL EMPLOYEES
// GET /employees
// =========================================================

async function getAllEmployees() {
    const skip =
        document.getElementById("skip").value || 0;

    const limit =
        document.getElementById("limit").value || 100;

    try {
        const employees = await apiRequest(
            `/employees?skip=${encodeURIComponent(skip)}` +
            `&limit=${encodeURIComponent(limit)}`
        );

        displayEmployees(
            employees,
            employeeTableBody
        );

        return employees;

    } catch (error) {
        console.error(error);
        return [];
    }
}


// =========================================================
// 3. SEARCH EMPLOYEES BY NAME
// GET /employees/search?name=...
// =========================================================

async function searchEmployeesByName() {
    const name = document
        .getElementById("search-name")
        .value
        .trim();

    if (!name) {
        showNotification(
            "Enter a full or partial employee name.",
            "error"
        );

        return;
    }

    try {
        const employees = await apiRequest(
            `/employees/search?name=${encodeURIComponent(name)}`
        );

        displayEmployees(
            employees,
            searchTableBody
        );

        showNotification(
            `${employees.length} matching employee(s) found.`,
            "success"
        );

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 4. FILTER BY DESIGNATION
// GET /employees/designation/{designation}
// =========================================================

async function filterByDesignation() {
    const designation = document
        .getElementById("search-designation")
        .value
        .trim();

    if (!designation) {
        showNotification(
            "Enter a designation.",
            "error"
        );

        return;
    }

    try {
        const employees = await apiRequest(
            `/employees/designation/` +
            encodeURIComponent(designation)
        );

        displayEmployees(
            employees,
            searchTableBody
        );

        showNotification(
            `${employees.length} employee(s) found.`,
            "success"
        );

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 5. FILTER BY SALARY RANGE
// GET /employees/salary-range
// =========================================================

async function filterBySalary() {
    const minimumSalary =
        document
            .getElementById("minimum-salary-input")
            .value || 0;

    const maximumSalary =
        document
            .getElementById("maximum-salary-input")
            .value || 100000000;

    if (Number(minimumSalary) > Number(maximumSalary)) {
        showNotification(
            "Minimum salary cannot exceed maximum salary.",
            "error"
        );

        return;
    }

    const endpoint =
        `/employees/salary-range` +
        `?minimum_salary=${encodeURIComponent(minimumSalary)}` +
        `&maximum_salary=${encodeURIComponent(maximumSalary)}`;

    try {
        const employees = await apiRequest(endpoint);

        displayEmployees(
            employees,
            searchTableBody
        );

        showNotification(
            `${employees.length} employee(s) found.`,
            "success"
        );

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 6. EMPLOYEE COUNT
// GET /employees/count
// =========================================================

async function getEmployeeCount() {
    try {
        const result = await apiRequest(
            "/employees/count"
        );

        document.getElementById(
            "total-employees"
        ).textContent = result.total_employees;

        return result;

    } catch (error) {
        console.error(error);
        return null;
    }
}


// =========================================================
// 7. SALARY STATISTICS
// GET /employees/statistics
// =========================================================

async function getStatistics() {
    try {
        const statistics = await apiRequest(
            "/employees/statistics"
        );

        document.getElementById(
            "total-employees"
        ).textContent = statistics.total_employees;

        document.getElementById(
            "minimum-salary"
        ).textContent = formatSalary(
            statistics.minimum_salary
        );

        document.getElementById(
            "maximum-salary"
        ).textContent = formatSalary(
            statistics.maximum_salary
        );

        document.getElementById(
            "average-salary"
        ).textContent = formatSalary(
            statistics.average_salary
        );

        return statistics;

    } catch (error) {
        console.error(error);
        return null;
    }
}


// =========================================================
// 8. CREATE MULTIPLE EMPLOYEES
// POST /employees/bulk
// =========================================================

async function createBulkEmployees() {
    const jsonText = document
        .getElementById("bulk-json")
        .value;

    try {
        const employeesData = JSON.parse(jsonText);

        if (!Array.isArray(employeesData)) {
            showNotification(
                "Bulk request body must be a JSON array.",
                "error"
            );

            return;
        }

        if (employeesData.length === 0) {
            showNotification(
                "Add at least one employee.",
                "error"
            );

            return;
        }

        const result = await apiRequest(
            "/employees/bulk",
            "POST",
            employeesData
        );

        showNotification(
            `${result.employees_created} employees created.`,
            "success"
        );

        await refreshDashboard();

    } catch (error) {
        if (error instanceof SyntaxError) {
            showNotification(
                "Invalid JSON. Check commas, quotes and brackets.",
                "error"
            );

            showApiResponse({
                error: "Invalid JSON format",
                details: error.message
            });
        } else {
            console.error(error);
        }
    }
}


// =========================================================
// 9. GET EMPLOYEE BY ID
// GET /employees/{employee_id}
// =========================================================

async function getEmployeeById() {
    const employeeId = document
        .getElementById("search-id")
        .value;

    if (!employeeId) {
        showNotification(
            "Enter an employee ID.",
            "error"
        );

        return;
    }

    try {
        const employee = await apiRequest(
            `/employees/${employeeId}`
        );

        displayEmployees(
            employee,
            searchTableBody
        );

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// LOAD EMPLOYEE INTO PUT FORM
// =========================================================

async function prepareEmployeeForUpdate(employeeId) {
    try {
        const employee = await apiRequest(
            `/employees/${employeeId}`
        );

        document.getElementById("put-id").value =
            employee.id;

        document.getElementById("put-name").value =
            employee.name;

        document.getElementById("put-age").value =
            employee.age;

        document.getElementById("put-designation").value =
            employee.designation;

        document.getElementById("put-salary").value =
            employee.salary;

        showSection("update-section");

        showNotification(
            "Employee loaded into the update form.",
            "success"
        );

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 10. REPLACE EMPLOYEE USING PUT
// PUT /employees/{employee_id}
// =========================================================

document
    .getElementById("put-form")
    .addEventListener("submit", async event => {
        event.preventDefault();

        const employeeId = document
            .getElementById("put-id")
            .value;

        const employeeData = {
            name: document
                .getElementById("put-name")
                .value
                .trim(),

            age: Number(
                document
                    .getElementById("put-age")
                    .value
            ),

            designation: document
                .getElementById("put-designation")
                .value
                .trim(),

            salary: Number(
                document
                    .getElementById("put-salary")
                    .value
            )
        };

        try {
            const employee = await apiRequest(
                `/employees/${employeeId}`,
                "PUT",
                employeeData
            );

            showNotification(
                `Employee ${employee.id} replaced successfully.`,
                "success"
            );

            await refreshDashboard();

        } catch (error) {
            console.error(error);
        }
    });


// =========================================================
// 11. PARTIAL EMPLOYEE UPDATE
// PATCH /employees/{employee_id}
// =========================================================

document
    .getElementById("patch-form")
    .addEventListener("submit", async event => {
        event.preventDefault();

        const employeeId = document
            .getElementById("patch-id")
            .value;

        const updateData = {};

        const name = document
            .getElementById("patch-name")
            .value
            .trim();

        const age = document
            .getElementById("patch-age")
            .value;

        const designation = document
            .getElementById("patch-designation")
            .value
            .trim();

        const salary = document
            .getElementById("patch-salary")
            .value;

        if (name) {
            updateData.name = name;
        }

        if (age) {
            updateData.age = Number(age);
        }

        if (designation) {
            updateData.designation = designation;
        }

        if (salary) {
            updateData.salary = Number(salary);
        }

        if (Object.keys(updateData).length === 0) {
            showNotification(
                "Enter at least one field to update.",
                "error"
            );

            return;
        }

        try {
            const employee = await apiRequest(
                `/employees/${employeeId}`,
                "PATCH",
                updateData
            );

            showNotification(
                `Employee ${employee.id} updated successfully.`,
                "success"
            );

            event.target.reset();

            await refreshDashboard();

        } catch (error) {
            console.error(error);
        }
    });


// =========================================================
// 12. UPDATE EMPLOYEE SALARY
// PATCH /employees/{employee_id}/salary
// =========================================================

async function updateSalary() {
    const employeeId = document
        .getElementById("salary-employee-id")
        .value;

    const salary = document
        .getElementById("salary-value")
        .value;

    if (!employeeId || !salary) {
        showNotification(
            "Enter both employee ID and new salary.",
            "error"
        );

        return;
    }

    try {
        const employee = await apiRequest(
            `/employees/${employeeId}/salary`,
            "PATCH",
            {
                salary: Number(salary)
            }
        );

        showNotification(
            `Salary updated for ${employee.name}.`,
            "success"
        );

        await refreshDashboard();

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 13. UPDATE EMPLOYEE DESIGNATION
// PATCH /employees/{employee_id}/designation
// =========================================================

async function updateDesignation() {
    const employeeId = document
        .getElementById("designation-employee-id")
        .value;

    const designation = document
        .getElementById("designation-value")
        .value
        .trim();

    if (!employeeId || !designation) {
        showNotification(
            "Enter both employee ID and designation.",
            "error"
        );

        return;
    }

    try {
        const employee = await apiRequest(
            `/employees/${employeeId}/designation`,
            "PATCH",
            {
                designation: designation
            }
        );

        showNotification(
            `Designation updated for ${employee.name}.`,
            "success"
        );

        await refreshDashboard();

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// 14. DELETE EMPLOYEE BY ID
// DELETE /employees/{employee_id}
// =========================================================

async function deleteEmployee(employeeId) {
    const confirmed = window.confirm(
        `Are you sure you want to delete employee ${employeeId}?`
    );

    if (!confirmed) {
        return;
    }

    try {
        await apiRequest(
            `/employees/${employeeId}`,
            "DELETE"
        );

        showNotification(
            `Employee ${employeeId} deleted successfully.`,
            "success"
        );

        await refreshDashboard();

    } catch (error) {
        console.error(error);
    }
}


async function deleteEmployeeByInput() {
    const employeeId = document
        .getElementById("delete-employee-id")
        .value;

    if (!employeeId) {
        showNotification(
            "Enter an employee ID.",
            "error"
        );

        return;
    }

    await deleteEmployee(employeeId);
}


// =========================================================
// 15. DELETE ALL EMPLOYEES
// DELETE /employees?confirm=true
// =========================================================

async function deleteAllEmployees() {
    const firstConfirmation = window.confirm(
        "This will permanently delete every employee. Continue?"
    );

    if (!firstConfirmation) {
        return;
    }

    const typedConfirmation = window.prompt(
        'Type DELETE ALL to confirm:'
    );

    if (typedConfirmation !== "DELETE ALL") {
        showNotification(
            "Delete-all operation cancelled.",
            "error"
        );

        return;
    }

    try {
        const result = await apiRequest(
            "/employees?confirm=true",
            "DELETE"
        );

        showNotification(
            `${result.employees_deleted} employees deleted.`,
            "success"
        );

        displayEmployees([], employeeTableBody);
        displayEmployees([], searchTableBody);

        await refreshDashboard();

    } catch (error) {
        console.error(error);
    }
}


// =========================================================
// REFRESH DASHBOARD
// =========================================================

async function refreshDashboard() {
    await Promise.all([
        getAllEmployees(),
        getStatistics()
    ]);
}


// =========================================================
// RUN WHEN THE PAGE LOADS
// =========================================================

document.addEventListener("DOMContentLoaded", async () => {
    await checkApiStatus();
    await refreshDashboard();
});