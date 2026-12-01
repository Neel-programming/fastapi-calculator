// Register page: check the form in the browser, then send it to POST /users/register.

// Same limits as UserCreate in app/schemas.py.
const MIN_USERNAME_LENGTH = 3;
const MIN_PASSWORD_LENGTH = 8;

const registerForm = document.getElementById("register-form");

// Return a list of {field, message} problems. An empty list means the form is valid.
function validateRegistration(data) {
    const problems = [];
    if (data.username.length < MIN_USERNAME_LENGTH) {
        problems.push({ field: "username", message: `Username must be at least ${MIN_USERNAME_LENGTH} characters.` });
    }
    if (!isValidEmail(data.email)) {
        problems.push({ field: "email", message: "Enter a valid email address." });
    }
    if (data.password.length < MIN_PASSWORD_LENGTH) {
        problems.push({ field: "password", message: `Password must be at least ${MIN_PASSWORD_LENGTH} characters.` });
    }
    if (data.password !== data.confirmPassword) {
        problems.push({ field: "confirm_password", message: "Passwords do not match." });
    }
    return problems;
}

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault(); // send JSON with fetch instead of a normal form post
    clearMessage();

    const fields = registerForm.elements;
    const data = {
        username: fields.username.value.trim(),
        email: fields.email.value.trim(),
        password: fields.password.value,
        confirmPassword: fields.confirm_password.value,
    };

    const problems = validateRegistration(data);
    markInvalid(registerForm, problems.map((p) => p.field));
    if (problems.length > 0) {
        showMessage(problems.map((p) => p.message), "error");
        return; // nothing is sent to the server
    }

    const button = registerForm.querySelector("button[type=submit]");
    button.disabled = true;
    try {
        const response = await fetch("/users/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: data.username,
                email: data.email,
                password: data.password,
            }),
        });
        if (response.status === 201) {
            const user = await response.json();
            registerForm.reset();
            showMessage(`Account created for ${user.email}. You can now log in.`, "success");
        } else {
            // For example 400 "Username or email already registered."
            showMessage(await readError(response), "error");
        }
    } catch {
        showMessage("Could not reach the server. Please try again.", "error");
    } finally {
        button.disabled = false;
    }
});