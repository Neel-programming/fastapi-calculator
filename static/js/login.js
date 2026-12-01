// Login page: check the form, send it to POST /users/login, save the JWT,
// then use the token to load the user from GET /users/me.

const loginForm = document.getElementById("login-form");
const session = document.getElementById("session");

function showLoggedIn(user) {
    document.getElementById("welcome").textContent =
        `Logged in as ${user.username} (${user.email}).`;
    loginForm.hidden = true;
    session.hidden = false;
}

function showLoginForm() {
    session.hidden = true;
    loginForm.hidden = false;
}

// Ask the server who owns the saved token. Returns the user, or null when
// there is no token or the server rejects it (expired, edited, or user deleted).
async function loadCurrentUser() {
    if (!getToken()) {
        return null;
    }
    const response = await authFetch("/users/me");
    if (!response.ok) {
        clearToken(); // a rejected token is useless, so forget it
        return null;
    }
    return response.json();
}

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    clearMessage();

    const email = loginForm.elements.email.value.trim();
    const password = loginForm.elements.password.value;

    const problems = [];
    if (!isValidEmail(email)) {
        problems.push({ field: "email", message: "Enter a valid email address." });
    }
    if (password === "") {
        problems.push({ field: "password", message: "Enter your password." });
    }
    markInvalid(loginForm, problems.map((p) => p.field));
    if (problems.length > 0) {
        showMessage(problems.map((p) => p.message), "error");
        return;
    }

    const button = loginForm.querySelector("button[type=submit]");
    button.disabled = true;
    try {
        const response = await fetch("/users/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, password }),
        });
        if (!response.ok) {
            // 401 means a wrong email or password: "Invalid email or password."
            showMessage(await readError(response), "error");
            return;
        }

        const data = await response.json();
        saveToken(data.access_token);
        loginForm.reset();

        // Prove the token works by calling a protected route with it.
        const user = await loadCurrentUser();
        if (user) {
            showLoggedIn(user);
            showMessage("Login successful.", "success");
        } else {
            showMessage("Could not load your account. Please log in again.", "error");
        }
    } catch {
        showMessage("Could not reach the server. Please try again.", "error");
    } finally {
        button.disabled = false;
    }
});

document.getElementById("logout").addEventListener("click", () => {
    clearToken();
    showLoginForm();
    showMessage("You have logged out.", "success");
});

// When the page opens with a token saved from an earlier visit, show who is logged in.
loadCurrentUser()
    .then((user) => {
        if (user) {
            showLoggedIn(user);
        }
    })
    .catch(() => {}); // server unreachable: just show the login form