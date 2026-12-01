// Shared helpers for the register and login pages.
// register.js and login.js load after this file and call these functions.

const TOKEN_KEY = "access_token";

// A quick format check: text@text.text with no spaces.
// The server still runs full email validation.
function isValidEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

// Show one message, or a list of messages, in the page's #message box.
// type is "error" or "success". textContent is used instead of innerHTML,
// so text from the server can never inject HTML into the page.
function showMessage(messages, type) {
    const box = document.getElementById("message");
    const list = Array.isArray(messages) ? messages : [messages];
    box.className = "message " + type;
    box.replaceChildren();
    if (list.length === 1) {
        box.textContent = list[0];
    } else {
        const ul = document.createElement("ul");
        for (const text of list) {
            const li = document.createElement("li");
            li.textContent = text;
            ul.append(li);
        }
        box.append(ul);
    }
    box.hidden = false;
}

function clearMessage() {
    const box = document.getElementById("message");
    box.hidden = true;
    box.replaceChildren();
}

// Outline the inputs whose names are in fieldNames, and move the cursor to the first one.
function markInvalid(form, fieldNames) {
    for (const input of form.querySelectorAll("input")) {
        if (fieldNames.includes(input.name)) {
            input.setAttribute("aria-invalid", "true");
        } else {
            input.removeAttribute("aria-invalid");
        }
    }
    if (fieldNames.length > 0) {
        form.elements[fieldNames[0]].focus();
    }
}

// The API returns errors as {"error": "message"}. Read that message.
async function readError(response) {
    try {
        const data = await response.json();
        return data.error || "Something went wrong. Please try again.";
    } catch {
        return "Something went wrong. Please try again.";
    }
}

// The JWT is kept in localStorage, so it survives page reloads.
function saveToken(token) {
    localStorage.setItem(TOKEN_KEY, token);
}

function getToken() {
    return localStorage.getItem(TOKEN_KEY);
}

function clearToken() {
    localStorage.removeItem(TOKEN_KEY);
}

// fetch() with the saved token in the Authorization header, for protected routes.
function authFetch(url, options = {}) {
    const headers = { ...options.headers, Authorization: "Bearer " + getToken() };
    return fetch(url, { ...options, headers });
}