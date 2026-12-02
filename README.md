# FastAPI Calculator with JWT Login, Front-End Pages, and Calculation BREAD

A FastAPI back end backed by PostgreSQL, with register and login pages in the browser. Users register, log in with their email to get a JWT, and the browser stores that token and sends it with protected requests. The API also lets logged-in users browse, read, edit, add, and delete their own calculations. Data is stored with SQLAlchemy and validated with Pydantic, passwords are hashed with bcrypt, and the project is tested at three levels and deployed to Docker Hub through GitHub Actions.

## Features

- `/register` and `/login` pages with client-side checks for username length, email format, password length, and matching passwords
- JWT stored in `localStorage` after login and sent as a Bearer token to protected routes
- `POST /users/register`, `POST /users/login`, and `GET /users/me`, with bcrypt password hashing
- Calculation BREAD routes (Browse, Read, Edit, Add, Delete) that only show the logged-in user's data
- SQLAlchemy `User` and `Calculation` models, linked by a foreign key
- Pydantic schemas: `UserCreate`, `UserLogin`, `UserRead`, `Token`, `CalculationCreate`, `CalculationRead`
- Interactive API documentation at `/docs` (Swagger UI) and `/redoc`
- Unit, integration, and Playwright end-to-end tests
- CI/CD pipeline that tests against a real PostgreSQL container, scans the image with Trivy, and pushes it to Docker Hub

## Project Structure

```
fastapi-calculator/
├── app/
│   ├── auth.py                  Password hashing, JWT tokens, get_current_user
│   ├── calculation_factory.py   Operation classes, CalculationFactory, build_calculation
│   ├── database.py              Engine, session, Base, and init_db
│   ├── models.py                SQLAlchemy User and Calculation models
│   ├── schemas.py               Pydantic user, token, and calculation schemas
│   ├── operations/              Arithmetic functions
│   └── routers/
│       ├── users.py             Register, login, and current-user routes
│       └── calculations.py      Calculation BREAD routes
├── templates/
│   ├── index.html               Calculator page
│   ├── register.html            Registration page
│   └── login.html               Login page
├── static/
│   ├── css/auth.css             Styles for the register and login pages
│   └── js/
│       ├── auth.js              Shared helpers: email check, messages, token storage
│       ├── register.js          Register form checks and POST /users/register
│       └── login.js             Login form, token saving, GET /users/me, log out
├── tests/
│   ├── unit/                    Factory, schema, hashing, token, and arithmetic tests
│   ├── integration/             Route, page, and PostgreSQL tests
│   └── e2e/                     Playwright browser tests for the pages
├── sql/setup.sql                Raw SQL from the database module
├── main.py                      FastAPI application and page routes
├── Dockerfile
├── docker-compose.yml           FastAPI, PostgreSQL, and pgAdmin
└── .github/workflows/test.yml
```

## Setup

```bash
git clone https://github.com/Neel-programming/fastapi-calculator.git
cd fastapi-calculator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m playwright install --with-deps chromium
```

## Running the Application

**Option 1: everything in Docker.** Start the app, PostgreSQL, and pgAdmin:

```bash
docker compose up --build
```

**Option 2: the app on your machine.** Start only the database in Docker, then run the app with uvicorn:

```bash
docker compose up -d db
uvicorn main:app --reload
```

Either way, open:

- Register page: http://localhost:8000/register
- Login page: http://localhost:8000/login
- Calculator page: http://localhost:8000
- API documentation: http://localhost:8000/docs
- pgAdmin (Option 1 only): http://localhost:5050

## Using the Front End

1. Open http://localhost:8000/register. Enter a username, an email, and a password of at least 8 characters, type the password again, and click **Create account**. A green message confirms the account.
2. Open http://localhost:8000/login. Enter the same email and password and click **Log in**. The page shows "Logged in as ..." and a **Log out** button.
3. Reload the page. You stay logged in, because the page sends the saved token to `GET /users/me`.
4. Click **Log out** to delete the token.

**Checks in the browser.** Before anything is sent, `register.js` checks that the username has at least 3 characters, the email looks like `name@domain.com`, the password has at least 8 characters, and both passwords match. Every problem is listed in red, and the fields that failed are outlined. The server runs the same checks again with Pydantic, so they cannot be skipped.

**Errors from the server.** Messages from the API are shown on the page, for example "Username or email already registered." (400) or "Invalid email or password." (401).

**Token handling.** After a successful login, `login.js` saves the JWT in `localStorage` under the key `access_token`, then calls `GET /users/me` with the header `Authorization: Bearer <token>`. If the server rejects the token (expired or edited), the page deletes it and shows the login form. A production app might keep the token in an HttpOnly cookie instead, so page scripts cannot read it.

## API Endpoints

| Method | Path                 | Auth   | Purpose                                         | Success |
|--------|----------------------|--------|-------------------------------------------------|---------|
| POST   | `/users/register`    | none   | Create an account                               | 201     |
| POST   | `/users/login`       | none   | Check the email and password and return a JWT   | 200     |
| GET    | `/users/me`          | Bearer | Return the logged-in user                       | 200     |
| GET    | `/calculations`      | Bearer | Browse your calculations, oldest first          | 200     |
| GET    | `/calculations/{id}` | Bearer | Read one calculation                            | 200     |
| PUT    | `/calculations/{id}` | Bearer | Edit a, b, and type; the result is recomputed   | 200     |
| POST   | `/calculations`      | Bearer | Add a calculation; the result is computed       | 201     |
| DELETE | `/calculations/{id}` | Bearer | Delete a calculation                            | 204     |
| GET    | `/health`            | none   | Health check used by Docker                     | 200     |

The pages are served by `GET /`, `GET /register`, and `GET /login`. They are hidden from `/docs` because they return HTML, not JSON.

Error responses use the form `{"error": "message"}`:

| Status | When                                                                      |
|--------|---------------------------------------------------------------------------|
| 400    | Invalid data (bad email, short password, divide by zero, taken username or email) |
| 401    | Missing, invalid, or expired token, or a wrong email or password          |
| 404    | The calculation does not exist or belongs to another user                 |

## Authentication

1. `POST /users/login` with `{"email": "...", "password": "..."}` returns `{"access_token": "...", "token_type": "bearer"}`.
2. Send the token with each protected request: `Authorization: Bearer <token>`.
3. Tokens expire after 30 minutes. Log in again to get a new one.

Security details:

- Passwords are stored only as bcrypt hashes and never appear in a response. Passwords over 72 bytes are rejected because bcrypt ignores anything past that.
- Emails are stored in lowercase, so `Neel@Example.com` and `neel@example.com` are the same account.
- A wrong password and an unknown email get the same 401 message and take the same time, so attackers cannot tell which emails have accounts.
- The owner of a calculation always comes from the token, never from the request body. Another user's calculation returns 404, so its existence is not revealed.
- Tokens are signed with `JWT_SECRET_KEY`. The built-in default is for development only; set your own in production, for example `-e JWT_SECRET_KEY=$(openssl rand -hex 32)`.

## Manual Testing with OpenAPI (/docs)

1. Start the app and open http://localhost:8000/docs.
2. **Register:** open `POST /users/register`, click **Try it out**, enter a username, email, and password, then click **Execute**. Expect `201`.
3. **Log in:** open `POST /users/login`, enter the same email and password, and click **Execute**. Expect `200`. Copy the `access_token` value, without the quotes.
4. **Authorize:** click **Authorize** at the top right, paste the token into **Value**, click **Authorize**, then **Close**. The lock icons on the protected routes close.
5. **Who am I:** `GET /users/me`. Expect `200` with your username and email.
6. **Add:** `POST /calculations` with `{"a": 10, "b": 4, "type": "Divide"}`. Expect `201` and `"result": 2.5`. Note the `id`.
7. **Browse:** `GET /calculations`. Expect `200` and a list containing the new calculation.
8. **Read:** `GET /calculations/{calc_id}` with that id. Expect `200`.
9. **Edit:** `PUT /calculations/{calc_id}` with `{"a": 6, "b": 7, "type": "Multiply"}`. Expect `200` and `"result": 42`.
10. **Delete:** `DELETE /calculations/{calc_id}`. Expect `204`. Reading it again returns `404`.
11. **Errors:** `POST /calculations` with `{"a": 10, "b": 0, "type": "Divide"}` returns `400` with `Cannot divide by zero.` Clicking **Authorize**, then **Logout**, makes every protected route return `401`.

The same documentation is available as a read-only page at http://localhost:8000/redoc.

## Calculation Model

| Column       | Type      | Notes                                              |
|--------------|-----------|----------------------------------------------------|
| `id`         | integer   | Primary key                                        |
| `a`          | float     | First operand                                      |
| `b`          | float     | Second operand                                     |
| `type`       | string    | `Add`, `Sub`, `Multiply`, or `Divide`              |
| `result`     | float     | Computed by the factory and stored                 |
| `user_id`    | integer   | Foreign key to `users.id`, `ON DELETE CASCADE`     |
| `created_at` | timestamp | Set automatically                                  |

**Stored result.** The result is computed when a calculation is added and saved in the `result` column, so browsing never recomputes anything. Editing a calculation runs the factory again and saves the new result.

**Validation happens in two places.**

- `CalculationCreate` (Pydantic) checks input before it reaches the database. It accepts only real numbers (no text, booleans, NaN, or infinity), matches the type regardless of case (`add` becomes `Add`), and rejects `Divide` with `b = 0`. The Add and Edit routes both use it.
- PostgreSQL enforces the same rules with check constraints, so a row that skips the schema is still rejected.

**Factory.** `CalculationFactory.create("Divide")` returns a `DivideOperation`. Each operation class reuses the functions in `app/operations`.

## Running Tests Locally

The integration and end-to-end tests need a running PostgreSQL database. Start only the database:

```bash
docker compose up -d db
```

Then run the tests:

```bash
pytest tests/unit              # factory, schemas, hashing, tokens, arithmetic (no database needed)
pytest tests/integration       # API routes, pages, and PostgreSQL
pytest tests/e2e -v --no-cov   # Playwright browser tests
pytest                         # everything
```

The tests connect using the `DATABASE_URL` environment variable. If it is not set, they default to `postgresql://postgres:postgres@localhost:5432/fastapi_db`, which matches the Compose database.

If a test fails with `column "a" of relation "calculations" does not exist`, the database still has an old `calculations` table. Reset it with `docker compose down -v`, then `docker compose up -d db`.

### Playwright End-to-End Tests

The E2E tests start their own copy of the app on port 8000 (the `fastapi_server` fixture in `tests/conftest.py`), then drive a headless Chromium browser. Port 8000 must be free, so stop the Compose web container first if it is running (`docker compose stop web`). The `--no-cov` flag skips the coverage table, which would show 0% because the app runs in a separate process from the tests; the unit and integration tests measure coverage.

`tests/e2e/test_auth_pages.py` covers the register and login pages:

| Type     | Test                                                        | Checks |
|----------|-------------------------------------------------------------|--------|
| Positive | `test_register_with_valid_data_shows_success`               | Server returns 201 and the page shows a success message |
| Positive | `test_login_with_correct_credentials_stores_token`          | Page shows "Logged in as ...", a JWT is saved in `localStorage`, and the token works on `/users/me` |
| Positive | `test_saved_token_keeps_the_user_logged_in_after_reload`    | After a reload, the saved token restores the session |
| Positive | `test_logout_clears_the_token`                              | Log out deletes the token and shows the form again |
| Negative | `test_register_with_short_password_shows_error`             | Error shown, field outlined, and no request sent to the server |
| Negative | `test_register_with_invalid_email_shows_error`              | Error shown for an email without `@` and a domain |
| Negative | `test_register_with_mismatched_passwords_shows_error`       | Error shown when the passwords differ |
| Negative | `test_register_with_taken_email_shows_server_error`         | Server returns 400 and the page shows its message |
| Negative | `test_login_with_wrong_password_shows_invalid_credentials`  | Server returns 401, the page shows "Invalid email or password.", and no token is saved |
| Negative | `test_login_with_unknown_email_shows_the_same_message`      | An unknown email gets the same 401 message |

`tests/e2e/test_e2e.py` covers the calculator page. Each run registers users with random emails such as `user_1a2b3c4d@example.com`, so the tests never collide with earlier runs.

## CI/CD

GitHub Actions runs on every push to `main`:

1. **Test:** starts a PostgreSQL service container and runs the unit and integration tests. It then runs the Playwright tests, whose fixture starts the FastAPI server against that database.
2. **Scan:** builds the Docker image and checks it with Trivy for critical and high vulnerabilities.
3. **Deploy:** if both pass, builds the image and pushes it to Docker Hub.

## Docker Hub

Image: https://hub.docker.com/r/neelprogramming/fastapi-calculator

The app creates its database tables on startup, so the image needs a PostgreSQL database to connect to. To run it from Docker Hub, start both containers on a shared network:

```bash
docker network create calc-net
docker run -d --name calc-db --network calc-net \
  -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=fastapi_db postgres:16
sleep 10
docker run -d --name calc-app --network calc-net -p 8000:8000 \
  -e DATABASE_URL=postgresql://postgres:postgres@calc-db:5432/fastapi_db \
  neelprogramming/fastapi-calculator:latest
```

Then open http://localhost:8000/register. The `sleep 10` gives PostgreSQL time to start before the app connects. After about 30 seconds, `docker ps` shows the app container as `healthy`.

To stop and remove both containers:

```bash
docker rm -f calc-app calc-db
docker network rm calc-net
```