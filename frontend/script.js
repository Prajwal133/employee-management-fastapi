// =========================================================
// APPLICATION CONFIGURATION
// =========================================================

// The frontend and backend are served by the same FastAPI server.
// Therefore, no hostname is required.
const API_BASE_URL = "";


// =========================================================
// COMMON PAGE ELEMENTS
// =========================================================

const notification =
    document.getElementById("notification");

const apiResponse =
    document.getElementById("api-response");

const employeeTableBody =
    document.getElementById(
        "employee-table-body"
    );

const searchTableBody =
    document.getElementById(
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
        options.headers["Content-Type"] =
            "application/json";

        options.body =
            JSON.stringify(requestBody);
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            options
        );

        let data = null;

        if (response.status !== 204) {
            const responseText =
                await response.text();

            if (responseText) {
                try {
                    data = JSON.parse(responseText);
                } catch (error) {
                    throw new Error(
                        "The server returned invalid JSON."
                    );
                }
            }
        }

        if (!response.ok) {
            let errorMessage =
                `Request failed with status ${response.status}.`;

            if (data && data.detail) {
                errorMessage =
                    typeof data.detail === "string"
                        ? data.detail
                        : JSON.stringify(
                            data.detail,
                            null,
                            2
                        );
            }

            throw new Error(errorMessage);
        }

        showApiResponse(
            data ?? {
                message:
                    "Operation completed successfully"
            }
        );

        return data;

    } catch (error) {
        showNotification(
            error.message,
            "error"
        );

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
    document
        .querySelectorAll(".page-section")
        .forEach(function (section) {
            section.classList.add("hidden");
        });

    const selectedSection =
        document.getElementById(sectionId);

    if (selectedSection) {
        selectedSection.classList.remove(
            "hidden"
        );
    }

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });
}


// =========================================================
// NOTIFICATIONS AND API RESPONSE
// =========================================================

function showNotification(
    message,
    type
) {
    if (!notification) {
        console.log(message);
        return;
    }

    notification.textContent = message;

    notification.className =
        `notification ${type}`;

    window.clearTimeout(
        showNotification.timeoutId
    );

    showNotification.timeoutId =
        window.setTimeout(
            function () {
                notification.className =
                    "notification";

                notification.textContent = "";
            },
            5000
        );
}


function showApiResponse(data) {
    if (!apiResponse) {
        return;
    }

    apiResponse.textContent =
        JSON.stringify(
            data,
            null,
            2
        );
}


function clearApiResponse() {
    if (apiResponse) {
        apiResponse.textContent =
            "No request sent yet.";
    }
}


// =========================================================
// HELPER FUNCTIONS
// =========================================================

function formatSalary(salary) {
    return Number(
        salary ?? 0
    ).toLocaleString(
        "en-IN",
        {
            style: "currency",
            currency: "INR",
            maximumFractionDigits: 2
        }
    );
}


function escapeHtml(value) {
    const element =
        document.createElement("div");

    element.textContent =
        value ?? "";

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
// DISPLAY EMPLOYEES
// =========================================================

function displayEmployees(
    employees,
    targetBody
) {
    if (!targetBody) {
        console.error(
            "Employee table body was not found."
        );

        return;
    }

    const employeeList =
        normalizeEmployees(employees);

    if (employeeList.length === 0) {
        targetBody.innerHTML = `
            <tr>
                <td
                    colspan="6"
                    class="empty-table-message"
                >
                    No employees found.
                </td>
            </tr>
        `;

        return;
    }

    targetBody.innerHTML =
        employeeList
            .map(function (employee) {
                return `
                    <tr>
                        <td>
                            ${employee.id}
                        </td>

                        <td>
                            ${escapeHtml(
                                employee.name
                            )}
                        </td>

                        <td>
                            ${employee.age}
                        </td>

                        <td>
                            ${escapeHtml(
                                employee.designation
                            )}
                        </td>

                        <td>
                            ${formatSalary(
                                employee.salary
                            )}
                        </td>

                        <td>
                            <button
                                type="button"
                                class="action-button edit-button"
                                onclick="prepareEmployeeForUpdate(${employee.id})"
                            >
                                Edit
                            </button>

                            <button
                                type="button"
                                class="action-button danger-button"
                                onclick="deleteEmployee(${employee.id})"
                            >
                                Delete
                            </button>
                        </td>
                    </tr>
                `;
            })
            .join("");
}


// =========================================================
// CHECK FASTAPI CONNECTION
// =========================================================

async function checkApiStatus() {
    const statusBox =
        document.getElementById(
            "api-status"
        );

    if (!statusBox) {
        return;
    }

    try {
        const response = await fetch("/");

        if (!response.ok) {
            throw new Error(
                "API unavailable"
            );
        }

        const data =
            await response.json();

        statusBox.textContent =
            "API Online";

        statusBox.className =
            "api-status online";

        showApiResponse(data);

    } catch (error) {
        statusBox.textContent =
            "API Offline";

        statusBox.className =
            "api-status offline";

        console.error(
            "API status error:",
            error
        );
    }
}


// =========================================================
// 1. CREATE EMPLOYEE
// POST /employees
// =========================================================

const createForm =
    document.getElementById(
        "create-form"
    );

if (createForm) {
    createForm.addEventListener(
        "submit",
        async function (event) {
            event.preventDefault();

            const employeeData = {
                name: document
                    .getElementById(
                        "create-name"
                    )
                    .value
                    .trim(),

                age: Number(
                    document
                        .getElementById(
                            "create-age"
                        )
                        .value
                ),

                designation: document
                    .getElementById(
                        "create-designation"
                    )
                    .value
                    .trim(),

                salary: Number(
                    document
                        .getElementById(
                            "create-salary"
                        )
                        .value
                )
            };

            try {
                const employee =
                    await apiRequest(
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
        }
    );
}


// =========================================================
// 2. GET ALL EMPLOYEES
// GET /employees
// =========================================================

async function getAllEmployees() {
    const skipElement =
        document.getElementById("skip");

    const limitElement =
        document.getElementById("limit");

    const skip =
        skipElement
            ? skipElement.value || 0
            : 0;

    const limit =
        limitElement
            ? limitElement.value || 100
            : 100;

    const endpoint =
        `/employees?skip=${encodeURIComponent(skip)}` +
        `&limit=${encodeURIComponent(limit)}`;

    console.log(
        "Requesting employees:",
        endpoint
    );

    try {
        const employees =
            await apiRequest(endpoint);

        if (!Array.isArray(employees)) {
            throw new Error(
                "Expected employee API to return an array."
            );
        }

        displayEmployees(
            employees,
            employeeTableBody
        );

        console.log(
            `${employees.length} employees displayed.`
        );

        return employees;

    } catch (error) {
        console.error(
            "Could not load employees:",
            error
        );

        if (employeeTableBody) {
            employeeTableBody.innerHTML = `
                <tr>
                    <td
                        colspan="6"
                        class="empty-table-message"
                    >
                        ${escapeHtml(
                            error.message
                        )}
                    </td>
                </tr>
            `;
        }

        return [];
    }
}


// =========================================================
// 3. SEARCH EMPLOYEES BY NAME
// =========================================================

async function searchEmployeesByName() {
    const name =
        document
            .getElementById(
                "search-name"
            )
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
        const employees =
            await apiRequest(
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
// =========================================================

async function filterByDesignation() {
    const designation =
        document
            .getElementById(
                "search-designation"
            )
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
        const employees =
            await apiRequest(
                `/employees/designation/${encodeURIComponent(designation)}`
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
// =========================================================

async function filterBySalary() {
    const minimumSalary =
        document
            .getElementById(
                "minimum-salary-input"
            )
            .value || 0;

    const maximumSalary =
        document
            .getElementById(
                "maximum-salary-input"
            )
            .value || 100000000;

    if (
        Number(minimumSalary) >
        Number(maximumSalary)
    ) {
        showNotification(
            "Minimum salary cannot exceed maximum salary.",
            "error"
        );

        return;
    }

    const endpoint =
        "/employees/salary-range" +
        `?minimum_salary=${encodeURIComponent(minimumSalary)}` +
        `&maximum_salary=${encodeURIComponent(maximumSalary)}`;

    try {
        const employees =
            await apiRequest(endpoint);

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
// =========================================================

async function getEmployeeCount() {
    try {
        const result =
            await apiRequest(
                "/employees/count"
            );

        const totalElement =
            document.getElementById(
                "total-employees"
            );

        if (totalElement) {
            totalElement.textContent =
                result.total_employees;
        }

        return result;

    } catch (error) {
        console.error(error);
        return null;
    }
}


// =========================================================
// 7. EMPLOYEE STATISTICS
// =========================================================

async function getStatistics() {
    console.log(
        "Requesting employee statistics."
    );

    try {
        const statistics =
            await apiRequest(
                "/employees/statistics"
            );

        document.getElementById(
            "total-employees"
        ).textContent =
            statistics.total_employees ?? 0;

        document.getElementById(
            "minimum-salary"
        ).textContent =
            formatSalary(
                statistics.minimum_salary ?? 0
            );

        document.getElementById(
            "maximum-salary"
        ).textContent =
            formatSalary(
                statistics.maximum_salary ?? 0
            );

        document.getElementById(
            "average-salary"
        ).textContent =
            formatSalary(
                statistics.average_salary ?? 0
            );

        return statistics;

    } catch (error) {
        console.error(
            "Could not load statistics:",
            error
        );

        return null;
    }
}


// =========================================================
// 8. CREATE MULTIPLE EMPLOYEES
// =========================================================

async function createBulkEmployees() {
    const jsonText =
        document
            .getElementById(
                "bulk-json"
            )
            .value;

    try {
        const employeesData =
            JSON.parse(jsonText);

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

        const result =
            await apiRequest(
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
                error:
                    "Invalid JSON format",
                details:
                    error.message
            });
        } else {
            console.error(error);
        }
    }
}


// =========================================================
// 9. GET EMPLOYEE BY ID
// =========================================================

async function getEmployeeById() {
    const employeeId =
        document
            .getElementById(
                "search-id"
            )
            .value;

    if (!employeeId) {
        showNotification(
            "Enter an employee ID.",
            "error"
        );

        return;
    }

    try {
        const employee =
            await apiRequest(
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

async function prepareEmployeeForUpdate(
    employeeId
) {
    try {
        const employee =
            await apiRequest(
                `/employees/${employeeId}`
            );

        document.getElementById(
            "put-id"
        ).value = employee.id;

        document.getElementById(
            "put-name"
        ).value = employee.name;

        document.getElementById(
            "put-age"
        ).value = employee.age;

        document.getElementById(
            "put-designation"
        ).value =
            employee.designation;

        document.getElementById(
            "put-salary"
        ).value = employee.salary;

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
// 10. PUT UPDATE
// =========================================================

const putForm =
    document.getElementById("put-form");

if (putForm) {
    putForm.addEventListener(
        "submit",
        async function (event) {
            event.preventDefault();

            const employeeId =
                document.getElementById(
                    "put-id"
                ).value;

            const employeeData = {
                name: document
                    .getElementById(
                        "put-name"
                    )
                    .value
                    .trim(),

                age: Number(
                    document
                        .getElementById(
                            "put-age"
                        )
                        .value
                ),

                designation: document
                    .getElementById(
                        "put-designation"
                    )
                    .value
                    .trim(),

                salary: Number(
                    document
                        .getElementById(
                            "put-salary"
                        )
                        .value
                )
            };

            try {
                const employee =
                    await apiRequest(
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
        }
    );
}


// =========================================================
// 11. PATCH UPDATE
// =========================================================

const patchForm =
    document.getElementById(
        "patch-form"
    );

if (patchForm) {
    patchForm.addEventListener(
        "submit",
        async function (event) {
            event.preventDefault();

            const employeeId =
                document.getElementById(
                    "patch-id"
                ).value;

            const updateData = {};

            const name =
                document
                    .getElementById(
                        "patch-name"
                    )
                    .value
                    .trim();

            const age =
                document
                    .getElementById(
                        "patch-age"
                    )
                    .value;

            const designation =
                document
                    .getElementById(
                        "patch-designation"
                    )
                    .value
                    .trim();

            const salary =
                document
                    .getElementById(
                        "patch-salary"
                    )
                    .value;

            if (name) {
                updateData.name = name;
            }

            if (age) {
                updateData.age =
                    Number(age);
            }

            if (designation) {
                updateData.designation =
                    designation;
            }

            if (salary) {
                updateData.salary =
                    Number(salary);
            }

            if (
                Object.keys(updateData)
                    .length === 0
            ) {
                showNotification(
                    "Enter at least one field to update.",
                    "error"
                );

                return;
            }

            try {
                const employee =
                    await apiRequest(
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
        }
    );
}


// =========================================================
// 12. UPDATE SALARY
// =========================================================

async function updateSalary() {
    const employeeId =
        document
            .getElementById(
                "salary-employee-id"
            )
            .value;

    const salary =
        document
            .getElementById(
                "salary-value"
            )
            .value;

    if (!employeeId || !salary) {
        showNotification(
            "Enter both employee ID and new salary.",
            "error"
        );

        return;
    }

    try {
        const employee =
            await apiRequest(
                `/employees/${employeeId}/salary`,
                "PATCH",
                {
                    salary:
                        Number(salary)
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
// 13. UPDATE DESIGNATION
// =========================================================

async function updateDesignation() {
    const employeeId =
        document
            .getElementById(
                "designation-employee-id"
            )
            .value;

    const designation =
        document
            .getElementById(
                "designation-value"
            )
            .value
            .trim();

    if (
        !employeeId ||
        !designation
    ) {
        showNotification(
            "Enter both employee ID and designation.",
            "error"
        );

        return;
    }

    try {
        const employee =
            await apiRequest(
                `/employees/${employeeId}/designation`,
                "PATCH",
                {
                    designation:
                        designation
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
// 14. DELETE EMPLOYEE
// =========================================================

async function deleteEmployee(
    employeeId
) {
    const confirmed =
        window.confirm(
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
    const employeeId =
        document
            .getElementById(
                "delete-employee-id"
            )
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
// =========================================================

async function deleteAllEmployees() {
    const firstConfirmation =
        window.confirm(
            "This will permanently delete every employee. Continue?"
        );

    if (!firstConfirmation) {
        return;
    }

    const typedConfirmation =
        window.prompt(
            "Type DELETE ALL to confirm:"
        );

    if (
        typedConfirmation !==
        "DELETE ALL"
    ) {
        showNotification(
            "Delete-all operation cancelled.",
            "error"
        );

        return;
    }

    try {
        const result =
            await apiRequest(
                "/employees?confirm=true",
                "DELETE"
            );

        showNotification(
            `${result.employees_deleted} employees deleted.`,
            "success"
        );

        displayEmployees(
            [],
            employeeTableBody
        );

        displayEmployees(
            [],
            searchTableBody
        );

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
// CHATBOT INITIALIZATION
// =========================================================

function initializeChatbot() {
    const chatOpenButton =
        document.getElementById(
            "chat-open-button"
        );

    const chatCloseButton =
        document.getElementById(
            "chat-close-button"
        );

    const chatWindow =
        document.getElementById(
            "chat-window"
        );

    const chatForm =
        document.getElementById(
            "chat-form"
        );

    const chatInput =
        document.getElementById(
            "chat-input"
        );

    const chatMessages =
        document.getElementById(
            "chat-messages"
        );

    const chatSendButton =
        document.getElementById(
            "chat-send-button"
        );

    const chatStatus =
        document.getElementById(
            "chat-status"
        );
    const chatUseDatabase =
    document.getElementById(
    "chat-use-database"
    );


    const chatDatabaseStatus =
    document.getElementById(
    "chat-database-status"
    );

    if (
        !chatOpenButton ||
        !chatCloseButton ||
        !chatWindow ||
        !chatForm ||
        !chatInput ||
        !chatMessages ||
        !chatSendButton ||
        !chatStatus ||
        !chatUseDatabase ||
        !chatDatabaseStatus
    ) {
        console.error(
            "Chatbot elements are missing from index.html."
        );

        return;
    }

    chatOpenButton.addEventListener(
        "click",
        function () {
            chatWindow.classList.remove(
                "chat-closed"
            );

            chatInput.focus();
        }
    );

    chatCloseButton.addEventListener(
        "click",
        function () {
            chatWindow.classList.add(
                "chat-closed"
            );
        }
    );
    chatUseDatabase.addEventListener(
    "change",
    function () {
    if (chatUseDatabase.checked) {
    chatDatabaseStatus.textContent =
    "Database mode enabled";


    chatDatabaseStatus.classList.add(
    "active"
    );


    chatStatus.textContent =
    "Employee database enabled";
    } else {
    chatDatabaseStatus.textContent =
    "General AI mode";


    chatDatabaseStatus.classList.remove(
    "active"
    );


    chatStatus.textContent =
    "Capgemini Generative Engine";
    }
    }
    );
    const suggestionButtons =
        document.querySelectorAll(
            ".chat-suggestions button"
        );

    suggestionButtons.forEach(
        function (button) {
            button.addEventListener(
                "click",
                function () {
                    chatInput.value =
                        button.dataset.prompt || "";

                    chatForm.requestSubmit();
                }
            );
        }
    );

    chatInput.addEventListener(
        "keydown",
        function (event) {
            if (
                event.key === "Enter" &&
                !event.shiftKey
            ) {
                event.preventDefault();

                chatForm.requestSubmit();
            }
        }
    );

    chatForm.addEventListener(
        "submit",
        async function (event) {
            event.preventDefault();

            const prompt =
                chatInput.value.trim();

            if (!prompt) {
                chatStatus.textContent =
                    "Please enter a question";

                chatInput.focus();

                return;
            }

            addUserMessage(prompt);

            chatInput.value = "";

            setChatLoading(true);

            const thinkingMessage =
                    addThinkingMessage(
                    chatUseDatabase.checked
                    );
            try {
                const response =
                    await fetch(
                        "/chat",
                        {
                            method: "POST",

                            headers: {
                                "Content-Type":
                                    "application/json"
                            },

                            body:
                                JSON.stringify({
                                   prompt: prompt,
                                use_database:
                                chatUseDatabase.checked  
                            })
                        }
                    );

                const responseText =
                    await response.text();

                let data;

                try {
                    data =
                        JSON.parse(
                            responseText
                        );
                } catch (error) {
                    throw new Error(
                        "The chat API returned invalid JSON."
                    );
                }

                thinkingMessage.remove();

                if (!response.ok) {
                    const detail =
                        data.detail ||
                        "Chat request failed.";

                    throw new Error(
                        typeof detail === "string"
                            ? detail
                            : JSON.stringify(
                                detail
                            )
                    );
                }

                if (!data.answer) {
                    throw new Error(
                        "The chatbot returned no answer."
                    );
                }

            addAssistantMessage(
            data.answer
            );


            // ---------------------------------------------------------
            // DISPLAY THE SPECIALIST AGENT
            // ---------------------------------------------------------

            const selectedAgent =
            data.selected_agent ||
            "GENERAL_AGENT";


            if (
            selectedAgent ===
            "EMPLOYEE_READ_AGENT"
            ) {
            chatStatus.textContent =
            "Employee Read Agent";
            } else if (
            selectedAgent ===
            "EMPLOYEE_SEMANTIC_AGENT"
            ) {
            chatStatus.textContent =
            "Employee Semantic Agent";
            } else if (
            selectedAgent ===
            "EMPLOYEE_WRITE_AGENT"
            ) {
            chatStatus.textContent =
            "Employee Write Agent";
            } else {
            chatStatus.textContent =
            "General Agent";
            }


            // ---------------------------------------------------------
            // REFRESH DASHBOARD AFTER A SUCCESSFUL DATABASE WRITE
            // ---------------------------------------------------------

            if (data.database_changed === true) {
            try {
            await refreshDashboard();


            chatStatus.textContent =
            "Employee Write Agent · Dashboard refreshed";


            showNotification(
            "Database operation completed. Dashboard refreshed.",
            "success"
            );
            } catch (refreshError) {
            console.error(
            "Dashboard refresh failed:",
            refreshError
            );


            chatStatus.textContent =
            "Employee Write Agent · Refresh failed";


            showNotification(
            "The database operation succeeded, but the dashboard could not refresh.",
            "error"
            );
            }
            }


            // ---------------------------------------------------------
            // LOG MULTI-AGENT DETAILS FOR DEBUGGING
            // ---------------------------------------------------------

            console.log(
            "Selected agent:",
            selectedAgent
            );


            console.log(
            "Retrieval type:",
            data.retrieval_type ||
            "not provided"
            );


            console.log(
            "Database changed:",
            data.database_changed === true
            );


            if (
            Array.isArray(data.executed_tools) &&
            data.executed_tools.length > 0
            ) {
            console.log(
            "Executed tools:",
            data.executed_tools
            );
            }
            } catch (error) {
                if (
                    thinkingMessage.isConnected
                ) {
                    thinkingMessage.remove();
                }

                addErrorMessage(
                    error.message
                );

                chatStatus.textContent =
                    "Request failed";

                console.error(
                    "Chatbot error:",
                    error
                );

            } finally {
                setChatLoading(false);

                chatInput.focus();
            }
        }
    );


    function createMessageContainer(
        role
    ) {
        const message =
            document.createElement("div");

        message.className =
            role === "user"
                ? "chat-message user-chat-message"
                : "chat-message bot-chat-message";

        const avatar =
            document.createElement("div");

        avatar.className =
            "chat-avatar";

        avatar.textContent =
            role === "user"
                ? "You"
                : "AI";

        const content =
            document.createElement("div");

        content.className =
            "chat-message-content";

        message.appendChild(avatar);
        message.appendChild(content);

        return {
            message: message,
            content: content
        };
    }


    function addUserMessage(text) {
        const result =
            createMessageContainer(
                "user"
            );

        result.content.textContent =
            text;

        chatMessages.appendChild(
            result.message
        );

        scrollChatToBottom();
    }


    function addAssistantMessage(text) {
        const result =
            createMessageContainer(
                "assistant"
            );

        renderStructuredText(
            text,
            result.content
        );

        chatMessages.appendChild(
            result.message
        );

        scrollChatToBottom();
    }


    function addThinkingMessage(
        useDatabase
        ) {
        const result =
        createMessageContainer(
        "assistant"
        );


        result.content.classList.add(
        "chat-thinking"
        );


        result.content.textContent =
        useDatabase
        ? "Checking the employee database..."
        : "Generating answer...";


        chatMessages.appendChild(
        result.message
        );


        scrollChatToBottom();


        return result.message;
    }


    function addErrorMessage(text) {
        const result =
            createMessageContainer(
                "assistant"
            );

        result.content.classList.add(
            "chat-error-content"
        );

        result.content.textContent =
            text;

        chatMessages.appendChild(
            result.message
        );

        scrollChatToBottom();
    }


        function setChatLoading(
        isLoading
        ) {
        chatInput.disabled =
        isLoading;


        chatSendButton.disabled =
        isLoading;


        chatUseDatabase.disabled =
        isLoading;


        if (isLoading) {
        chatStatus.textContent =
        chatUseDatabase.checked
        ? "Supervisor selecting an employee agent..."
        : "General Agent generating answer...";
        }
        }


    function scrollChatToBottom() {
        chatMessages.scrollTop =
            chatMessages.scrollHeight;
    }
}


// =========================================================
// CHATBOT STRUCTURED RESPONSE RENDERING
// =========================================================

function renderStructuredText(
    text,
    targetElement
) {
    const lines =
        String(text)
            .replace(/\r/g, "")
            .split("\n");

    let currentList = null;
    let currentListType = null;

    for (
        const originalLine
        of lines
    ) {
        const line =
            originalLine.trim();

        if (!line) {
            currentList = null;
            currentListType = null;
            continue;
        }

        const headingMatch =
            line.match(
                /^#{1,6}\s+(.+)$/
            );

        if (headingMatch) {
            currentList = null;
            currentListType = null;

            const heading =
                document.createElement(
                    "h4"
                );

            appendFormattedText(
                heading,
                headingMatch[1]
            );

            targetElement.appendChild(
                heading
            );

            continue;
        }

        const numberedMatch =
            line.match(
                /^\d+\.\s+(.+)$/
            );

        if (numberedMatch) {
            if (
                currentListType !==
                "ordered"
            ) {
                currentList =
                    document.createElement(
                        "ol"
                    );

                targetElement.appendChild(
                    currentList
                );

                currentListType =
                    "ordered";
            }

            const item =
                document.createElement(
                    "li"
                );

            appendFormattedText(
                item,
                numberedMatch[1]
            );

            currentList.appendChild(
                item
            );

            continue;
        }

        const bulletMatch =
            line.match(
                /^[-*]\s+(.+)$/
            );

        if (bulletMatch) {
            if (
                currentListType !==
                "unordered"
            ) {
                currentList =
                    document.createElement(
                        "ul"
                    );

                targetElement.appendChild(
                    currentList
                );

                currentListType =
                    "unordered";
            }

            const item =
                document.createElement(
                    "li"
                );

            appendFormattedText(
                item,
                bulletMatch[1]
            );

            currentList.appendChild(
                item
            );

            continue;
        }

        currentList = null;
        currentListType = null;

        const paragraph =
            document.createElement("p");

        appendFormattedText(
            paragraph,
            line
        );

        targetElement.appendChild(
            paragraph
        );
    }
}


// =========================================================
// SAFE **BOLD** FORMATTING
// =========================================================

function appendFormattedText(
    parent,
    text
) {
    const parts =
        String(text).split(
            /(\*\*.*?\*\*)/g
        );

    for (const part of parts) {
        if (
            part.startsWith("**") &&
            part.endsWith("**") &&
            part.length > 4
        ) {
            const strong =
                document.createElement(
                    "strong"
                );

            strong.textContent =
                part.slice(2, -2);

            parent.appendChild(
                strong
            );
        } else {
            parent.appendChild(
                document.createTextNode(
                    part
                )
            );
        }
    }
}


// =========================================================
// START APPLICATION
// =========================================================

document.addEventListener(
    "DOMContentLoaded",
    async function () {
        console.log(
            "Application initialization started."
        );

        try {
            initializeChatbot();
        } catch (error) {
            console.error(
                "Chatbot initialization failed:",
                error
            );
        }

        try {
            await checkApiStatus();
        } catch (error) {
            console.error(
                "API status check failed:",
                error
            );
        }

        try {
            await getAllEmployees();
        } catch (error) {
            console.error(
                "Employee loading failed:",
                error
            );
        }

        try {
            await getStatistics();
        } catch (error) {
            console.error(
                "Statistics loading failed:",
                error
            );
        }

        console.log(
            "Application initialization completed."
        );
    }
);