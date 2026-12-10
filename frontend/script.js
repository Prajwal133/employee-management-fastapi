const API_BASE_URL = "http://localhost:8000";

const notification = document.getElementById("notification");
const apiResponse = document.getElementById("api-response");
const employeeTableBody = document.getElementById("employee-table-body");
const searchTableBody = document.getElementById("search-table-body");

async function apiRequest(endpoint, method = "GET", requestBody = null) {
    const options = { method, headers: {} };
    if (requestBody !== null) {
        options.headers["Content-Type"] = "application/json";
        options.body = JSON.stringify(requestBody);
    }
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        let data = null;
        if (response.status !== 204) data = await response.json();
        if (!response.ok) {
            let errorMessage = "The request failed.";
            if (data?.detail) {
                errorMessage = typeof data.detail === "string"
                    ? data.detail
                    : JSON.stringify(data.detail, null, 2);
            }
            throw new Error(errorMessage);
        }
        showApiResponse(data ?? { message: "Operation completed successfully" });
        return data;
    } catch (error) {
        showNotification(error.message, "error");
        showApiResponse({ error: error.message, endpoint, method });
        throw error;
    }
}

function showSection(sectionId) {
    document.querySelectorAll(".page-section").forEach(section => section.classList.add("hidden"));
    document.getElementById(sectionId).classList.remove("hidden");
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function showNotification(message, type) {
    notification.textContent = message;
    notification.className = `notification ${type}`;
    window.clearTimeout(showNotification.timeoutId);
    showNotification.timeoutId = window.setTimeout(() => {
        notification.className = "notification";
        notification.textContent = "";
    }, 5000);
}

function showApiResponse(data) { apiResponse.textContent = JSON.stringify(data, null, 2); }
function clearApiResponse() { apiResponse.textContent = "No request sent yet."; }
function formatSalary(salary) {
    return Number(salary).toLocaleString("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 2 });
}
function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = value ?? "";
    return element.innerHTML;
}
function normalizeEmployees(data) { return Array.isArray(data) ? data : data ? [data] : []; }

function displayEmployees(employees, targetBody) {
    employees = normalizeEmployees(employees);
    if (!employees.length) {
        targetBody.innerHTML = `<tr><td colspan="6" class="empty-table-message">No employees found.</td></tr>`;
        return;
    }
    targetBody.innerHTML = employees.map(employee => `
        <tr>
            <td>${employee.id}</td>
            <td>${escapeHtml(employee.name)}</td>
            <td>${employee.age}</td>
            <td>${escapeHtml(employee.designation)}</td>
            <td>${formatSalary(employee.salary)}</td>
            <td>
                <button class="action-button edit-button" onclick="prepareEmployeeForUpdate(${employee.id})">Edit</button>
                <button class="action-button danger-button" onclick="deleteEmployee(${employee.id})">Delete</button>
            </td>
        </tr>`).join("");
}

async function checkApiStatus() {
    const statusBox = document.getElementById("api-status");
    try {
        const response = await fetch("/");
        if (!response.ok) throw new Error("API unavailable");
        const data = await response.json();
        statusBox.textContent = "API Online";
        statusBox.className = "api-status online";
        showApiResponse(data);
    } catch {
        statusBox.textContent = "API Offline";
        statusBox.className = "api-status offline";
    }
}

document.getElementById("create-form").addEventListener("submit", async event => {
    event.preventDefault();
    const employeeData = {
        name: document.getElementById("create-name").value.trim(),
        age: Number(document.getElementById("create-age").value),
        designation: document.getElementById("create-designation").value.trim(),
        salary: Number(document.getElementById("create-salary").value)
    };
    try {
        const employee = await apiRequest("/employees", "POST", employeeData);
        showNotification(`Employee ${employee.name} created successfully.`, "success");
        event.target.reset();
        await refreshDashboard();
    } catch (error) { console.error(error); }
});

async function getAllEmployees() {
    const skip = document.getElementById("skip").value || 0;
    const limit = document.getElementById("limit").value || 100;
    try {
        const employees = await apiRequest(`/employees?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`);
        displayEmployees(employees, employeeTableBody);
        return employees;
    } catch (error) { console.error(error); return []; }
}

async function searchEmployeesByName() {
    const name = document.getElementById("search-name").value.trim();
    if (!name) return showNotification("Enter a full or partial employee name.", "error");
    try {
        const employees = await apiRequest(`/employees/search?name=${encodeURIComponent(name)}`);
        displayEmployees(employees, searchTableBody);
        showNotification(`${employees.length} matching employee(s) found.`, "success");
    } catch (error) { console.error(error); }
}

async function filterByDesignation() {
    const designation = document.getElementById("search-designation").value.trim();
    if (!designation) return showNotification("Enter a designation.", "error");
    try {
        const employees = await apiRequest(`/employees/designation/${encodeURIComponent(designation)}`);
        displayEmployees(employees, searchTableBody);
        showNotification(`${employees.length} employee(s) found.`, "success");
    } catch (error) { console.error(error); }
}

async function filterBySalary() {
    const minimumSalary = document.getElementById("minimum-salary-input").value || 0;
    const maximumSalary = document.getElementById("maximum-salary-input").value || 100000000;
    if (Number(minimumSalary) > Number(maximumSalary)) return showNotification("Minimum salary cannot exceed maximum salary.", "error");
    try {
        const employees = await apiRequest(`/employees/salary-range?minimum_salary=${encodeURIComponent(minimumSalary)}&maximum_salary=${encodeURIComponent(maximumSalary)}`);
        displayEmployees(employees, searchTableBody);
        showNotification(`${employees.length} employee(s) found.`, "success");
    } catch (error) { console.error(error); }
}

async function getEmployeeCount() {
    try {
        const result = await apiRequest("/employees/count");
        document.getElementById("total-employees").textContent = result.total_employees;
        return result;
    } catch (error) { console.error(error); return null; }
}

async function getStatistics() {
    try {
        const statistics = await apiRequest("/employees/statistics");
        document.getElementById("total-employees").textContent = statistics.total_employees;
        document.getElementById("minimum-salary").textContent = formatSalary(statistics.minimum_salary);
        document.getElementById("maximum-salary").textContent = formatSalary(statistics.maximum_salary);
        document.getElementById("average-salary").textContent = formatSalary(statistics.average_salary);
        return statistics;
    } catch (error) { console.error(error); return null; }
}

async function createBulkEmployees() {
    const jsonText = document.getElementById("bulk-json").value;
    try {
        const employeesData = JSON.parse(jsonText);
        if (!Array.isArray(employeesData)) return showNotification("Bulk request body must be a JSON array.", "error");
        if (!employeesData.length) return showNotification("Add at least one employee.", "error");
        const result = await apiRequest("/employees/bulk", "POST", employeesData);
        showNotification(`${result.employees_created} employees created.`, "success");
        await refreshDashboard();
    } catch (error) {
        if (error instanceof SyntaxError) {
            showNotification("Invalid JSON. Check commas, quotes and brackets.", "error");
            showApiResponse({ error: "Invalid JSON format", details: error.message });
        } else console.error(error);
    }
}

async function getEmployeeById() {
    const employeeId = document.getElementById("search-id").value;
    if (!employeeId) return showNotification("Enter an employee ID.", "error");
    try {
        const employee = await apiRequest(`/employees/${employeeId}`);
        displayEmployees(employee, searchTableBody);
    } catch (error) { console.error(error); }
}

async function prepareEmployeeForUpdate(employeeId) {
    try {
        const employee = await apiRequest(`/employees/${employeeId}`);
        document.getElementById("put-id").value = employee.id;
        document.getElementById("put-name").value = employee.name;
        document.getElementById("put-age").value = employee.age;
        document.getElementById("put-designation").value = employee.designation;
        document.getElementById("put-salary").value = employee.salary;
        showSection("update-section");
        showNotification("Employee loaded into the update form.", "success");
    } catch (error) { console.error(error); }
}

document.getElementById("put-form").addEventListener("submit", async event => {
    event.preventDefault();
    const employeeId = document.getElementById("put-id").value;
    const employeeData = {
        name: document.getElementById("put-name").value.trim(),
        age: Number(document.getElementById("put-age").value),
        designation: document.getElementById("put-designation").value.trim(),
        salary: Number(document.getElementById("put-salary").value)
    };
    try {
        const employee = await apiRequest(`/employees/${employeeId}`, "PUT", employeeData);
        showNotification(`Employee ${employee.id} replaced successfully.`, "success");
        await refreshDashboard();
    } catch (error) { console.error(error); }
});

document.getElementById("patch-form").addEventListener("submit", async event => {
    event.preventDefault();
    const employeeId = document.getElementById("patch-id").value;
    const updateData = {};
    const name = document.getElementById("patch-name").value.trim();
    const age = document.getElementById("patch-age").value;
    const designation = document.getElementById("patch-designation").value.trim();
    const salary = document.getElementById("patch-salary").value;
    if (name) updateData.name = name;
    if (age) updateData.age = Number(age);
    if (designation) updateData.designation = designation;
    if (salary) updateData.salary = Number(salary);
    if (!Object.keys(updateData).length) return showNotification("Enter at least one field to update.", "error");
    try {
        const employee = await apiRequest(`/employees/${employeeId}`, "PATCH", updateData);
        showNotification(`Employee ${employee.id} updated successfully.`, "success");
        event.target.reset();
        await refreshDashboard();
    } catch (error) { console.error(error); }
});

async function updateSalary() {
    const employeeId = document.getElementById("salary-employee-id").value;
    const salary = document.getElementById("salary-value").value;
    if (!employeeId || !salary) return showNotification("Enter both employee ID and new salary.", "error");
    try {
        const employee = await apiRequest(`/employees/${employeeId}/salary`, "PATCH", { salary: Number(salary) });
        showNotification(`Salary updated for ${employee.name}.`, "success");
        await refreshDashboard();
    } catch (error) { console.error(error); }
}

async function updateDesignation() {
    const employeeId = document.getElementById("designation-employee-id").value;
    const designation = document.getElementById("designation-value").value.trim();
    if (!employeeId || !designation) return showNotification("Enter both employee ID and designation.", "error");
    try {
        const employee = await apiRequest(`/employees/${employeeId}/designation`, "PATCH", { designation });
        showNotification(`Designation updated for ${employee.name}.`, "success");
        await refreshDashboard();
    } catch (error) { console.error(error); }
}

async function deleteEmployee(employeeId) {
    if (!window.confirm(`Are you sure you want to delete employee ${employeeId}?`)) return;
    try {
        await apiRequest(`/employees/${employeeId}`, "DELETE");
        showNotification(`Employee ${employeeId} deleted successfully.`, "success");
        await refreshDashboard();
    } catch (error) { console.error(error); }
}

async function deleteEmployeeByInput() {
    const employeeId = document.getElementById("delete-employee-id").value;
    if (!employeeId) return showNotification("Enter an employee ID.", "error");
    await deleteEmployee(employeeId);
}

async function deleteAllEmployees() {
    if (!window.confirm("This will permanently delete every employee. Continue?")) return;
    if (window.prompt("Type DELETE ALL to confirm:") !== "DELETE ALL") return showNotification("Delete-all operation cancelled.", "error");
    try {
        const result = await apiRequest("/employees?confirm=true", "DELETE");
        showNotification(`${result.employees_deleted} employees deleted.`, "success");
        displayEmployees([], employeeTableBody);
        displayEmployees([], searchTableBody);
        await refreshDashboard();
    } catch (error) { console.error(error); }
}

async function refreshDashboard() { await Promise.all([getAllEmployees(), getStatistics()]); }

document.addEventListener("DOMContentLoaded", async () => {
    await checkApiStatus();
    await refreshDashboard();
    initializeChatbot();
});

function initializeChatbot() {
    const chatOpenButton = document.getElementById("chat-open-button");
    const chatCloseButton = document.getElementById("chat-close-button");
    const chatWindow = document.getElementById("chat-window");
    const chatForm = document.getElementById("chat-form");
    const chatInput = document.getElementById("chat-input");
    const chatMessages = document.getElementById("chat-messages");
    const chatSendButton = document.getElementById("chat-send-button");
    const chatStatus = document.getElementById("chat-status");

    if (![chatOpenButton, chatCloseButton, chatWindow, chatForm, chatInput, chatMessages, chatSendButton, chatStatus].every(Boolean)) {
        console.error("Chatbot elements are missing from index.html");
        return;
    }

    chatOpenButton.addEventListener("click", () => {
        chatWindow.classList.remove("chat-closed");
        chatInput.focus();
    });
    chatCloseButton.addEventListener("click", () => chatWindow.classList.add("chat-closed"));
    chatInput.addEventListener("keydown", event => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            chatForm.requestSubmit();
        }
    });

    chatForm.addEventListener("submit", async event => {
        event.preventDefault();
        const prompt = chatInput.value.trim();
        if (!prompt) {
            chatStatus.textContent = "Please enter a question";
            chatInput.focus();
            return;
        }
        addUserMessage(prompt);
        chatInput.value = "";
        setChatLoading(true);
        const thinkingMessage = addThinkingMessage();
        try {
            const response = await fetch("/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ prompt })
            });
            const raw = await response.text();
            let data;
            try { data = JSON.parse(raw); }
            catch { throw new Error("The server returned a non-JSON response."); }
            thinkingMessage.remove();
            if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || "Chat request failed"));
            if (!data.answer) throw new Error("The chatbot returned no answer.");
            addAssistantMessage(data.answer);
            chatStatus.textContent = `Ready · ${data.model || "AI"}`;
        } catch (error) {
            if (thinkingMessage.isConnected) thinkingMessage.remove();
            addErrorMessage(error.message);
            chatStatus.textContent = "Request failed";
            console.error(error);
        } finally {
            setChatLoading(false);
            chatInput.focus();
        }
    });

    function createMessageContainer(role) {
        const message = document.createElement("div");
        message.className = role === "user" ? "chat-message user-chat-message" : "chat-message bot-chat-message";
        const avatar = document.createElement("div");
        avatar.className = "chat-avatar";
        avatar.textContent = role === "user" ? "You" : "AI";
        const content = document.createElement("div");
        content.className = "chat-message-content";
        message.append(avatar, content);
        return { message, content };
    }

    function addUserMessage(text) {
        const { message, content } = createMessageContainer("user");
        content.textContent = text;
        chatMessages.appendChild(message);
        scrollChatToBottom();
    }
    function addAssistantMessage(text) {
        const { message, content } = createMessageContainer("assistant");
        renderStructuredText(text, content);
        chatMessages.appendChild(message);
        scrollChatToBottom();
    }
    function addThinkingMessage() {
        const { message, content } = createMessageContainer("assistant");
        content.classList.add("chat-thinking");
        content.textContent = "Generating answer...";
        chatMessages.appendChild(message);
        scrollChatToBottom();
        return message;
    }
    function addErrorMessage(text) {
        const { message, content } = createMessageContainer("assistant");
        content.classList.add("chat-error-content");
        content.textContent = text;
        chatMessages.appendChild(message);
        scrollChatToBottom();
    }
    function setChatLoading(isLoading) {
        chatInput.disabled = isLoading;
        chatSendButton.disabled = isLoading;
        if (isLoading) chatStatus.textContent = "Generating answer...";
    }
    function scrollChatToBottom() { chatMessages.scrollTop = chatMessages.scrollHeight; }
}

function renderStructuredText(text, targetElement) {
    const lines = String(text).replace(/\r/g, "").split("\n");
    let currentList = null;
    let currentListType = null;
    for (const originalLine of lines) {
        const line = originalLine.trim();
        if (!line) { currentList = null; currentListType = null; continue; }
        const numberedMatch = line.match(/^(\d+)\.\s+(.+)$/);
        if (numberedMatch) {
            if (currentListType !== "ordered") {
                currentList = document.createElement("ol");
                targetElement.appendChild(currentList);
                currentListType = "ordered";
            }
            const item = document.createElement("li");
            appendFormattedText(item, numberedMatch[2]);
            currentList.appendChild(item);
            continue;
        }
        const bulletMatch = line.match(/^[-*]\s+(.+)$/);
        if (bulletMatch) {
            if (currentListType !== "unordered") {
                currentList = document.createElement("ul");
                targetElement.appendChild(currentList);
                currentListType = "unordered";
            }
            const item = document.createElement("li");
            appendFormattedText(item, bulletMatch[1]);
            currentList.appendChild(item);
            continue;
        }
        currentList = null;
        currentListType = null;
        if (/^#{1,6}\s+/.test(line)) {
            const heading = document.createElement("h4");
            appendFormattedText(heading, line.replace(/^#+\s*/, ""));
            targetElement.appendChild(heading);
            continue;
        }
        const paragraph = document.createElement("p");
        appendFormattedText(paragraph, line);
        targetElement.appendChild(paragraph);
    }
}

function appendFormattedText(parent, text) {
    const parts = String(text).split(/(\*\*.*?\*\*)/g);
    for (const part of parts) {
        if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
            const strong = document.createElement("strong");
            strong.textContent = part.slice(2, -2);
            parent.appendChild(strong);
        } else parent.appendChild(document.createTextNode(part));
    }
}
