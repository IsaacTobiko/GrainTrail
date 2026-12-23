# GrainTrail

Follow your grain from the border to the buyer.

GrainTrail is a deal tracker for maize brokers and buyers at the Kenya and Tanzania border. Brokers log each deal, add trucks to it, and track every load from the border to the buyer. Built with FastAPI and Next.js.

## Why it exists

At border yards, maize moves fast and on trust. A load stopped over moisture, missing papers or overloading can wipe out a broker's whole margin. Buyers wait for hours without knowing where their truck is. GrainTrail gives every deal one shared record that all sides can trust.

## Status

Work in progress. It runs locally and is not hosted.

## Built

- One phone number flow for login and sign up, with limits on code requests and wrong guesses
- Roles: broker, buyer, seller, transporter
- Deals with stages: negotiating, agreed, in transit, delivered, paid, cancelled
- Brokers add a seller or buyer to a deal by phone number
- Loads (trucks) on a deal, with the status flow ordered, loading, weighed, cleared, in transit, delivered, closed, and a driver assigned by phone number
- Stopped loads with a reason and estimated cost
- An audit log of logins, sign ups, deal changes and load changes, with a history route for the broker
- A broker dashboard, a transporter dashboard and a deal page
- Screens that fit phones, laptops and big screens
- Automated tests for auth, deals, loads, settings, rate limits, input security and the audit log
- Docker Compose setup
- A daily security check script

## Tech stack

| Layer    | Tools                                     |
| -------- | ----------------------------------------- |
| Frontend | Next.js, TypeScript, Tailwind CSS         |
| Backend  | FastAPI, SQLAlchemy, Alembic, Pydantic    |
| Data     | PostgreSQL                                |
| Auth     | Phone number OTP, JWT in httpOnly cookies |
| Tooling  | Docker Compose, pytest                    |

## Architecture

```text
Next.js  ->  FastAPI  ->  PostgreSQL
```

## What's simulated

- SMS codes print in the server log. No real text messages are sent.

## Security

### Login

- Login and sign up share one flow. Every number gets the same answer, so nobody can check which numbers have accounts.
- OTP limits: 3 codes per number per 10 minutes, and 5 wrong guesses per code.
- Per IP limits: 10 code requests and 20 code checks per minute (kept in memory).
- Adding a seller, buyer or driver by phone number is limited to 20 tries per minute per IP address.
- OTP codes print in the server log only when `SHOW_OTP_IN_LOGS=true`. It is off by default. Turn it on for local demos only.
- Registering does not log the user in.
- The sign up token lasts 10 minutes and cannot be used as a login token.
- A strict script policy runs in report only mode, so we can see what a stricter policy would block before we enforce it.

### Sessions

- Short lived JWTs (30 minutes) in httpOnly cookies.
- The cookie is `SameSite=Lax`, so other sites cannot post with it.
- The cookie `Secure` flag is off by default for localhost. Set `COOKIE_SECURE=true` over HTTPS.
- A new login code cancels all older unused codes.
- Logout increments the user's token version, invalidating existing tokens and signing out every device.

### Input and output

- No raw SQL. All queries use SQLAlchemy with bound values.
- Pydantic validation on all input.
- Input rules: fixed maize types, plate number format, no angle brackets in names or stop reasons.
- Deals are limited to 100,000 bags and 100,000 KES per bag. A deal can have at most 50 trucks. Lists are paginated with at most 100 items per page.
- Security headers on the API and the web app (CSP, no framing, no content sniffing).
- CORS allows only the web app address.
- The web app never renders raw HTML. A lint rule and the daily check block `dangerouslySetInnerHTML`, `eval` and similar patterns.
- A Trusted Types policy runs in report only mode.
- Request bodies over 10 KB are rejected.
- The API docs page can be turned off with `ENABLE_DOCS=false`. Turn it off on a live server.
- Tests prove that users cannot read or change other users' deals and loads, and that every route needs a login.
- Unexpected errors return a generic message and an error id. The log keeps the error type and code lines, never the message or values. Validation errors do not repeat the input.

### Access and secrets

- Role checks on deals and loads.
- Audit log: who did what and when. Entries are only added, never edited or deleted by the API.
- `SECRET_KEY` must be at least 32 characters. The app will not start with a shorter key.
- Docker requires `SECRET_KEY`, `POSTGRES_PASSWORD` and `APP_DB_PASSWORD`. There are no default secret values.
- Docker containers run as non-root users with all extra Linux capabilities dropped.
- The API connects to PostgreSQL using a limited database user. It cannot create or drop tables or update or delete audit log entries. Migrations run separately using the database owner account.
- Secrets are stored in environment files and must never be committed.
- `.env.example` files contain configuration templates, not actual secrets.
- The security check script scans tracked files for possible secret values.
- Failed logins, locked codes, blocked requests and failed auth checks are logged. Phone numbers are masked and codes are never logged.

## Project structure

```text
backend/    FastAPI app, models, routers, tests
frontend/   Next.js app
scripts/    Daily security check
docs/       Design documents
```

Full design: [docs/DESIGN.md](docs/DESIGN.md)

## Run locally

You need Python 3.12 or newer, Node.js 20 or newer, and PostgreSQL 16 or newer.

### Create the database

```bash
sudo -u postgres psql -c "CREATE USER graintrail WITH PASSWORD 'CHANGE_ME';"
sudo -u postgres psql -c "CREATE DATABASE graintrail OWNER graintrail;"
```

### Backend

```bash
git clone git@github.com:IsaacTobiko/GrainTrail.git
cd GrainTrail/backend

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env` with:

```env
DATABASE_URL=postgresql+psycopg://graintrail:CHANGE_ME@localhost:5432/graintrail
SECRET_KEY=your-generated-secret-key
```

Generate a secret key with:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

Then run the migrations and start the API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

In a second terminal:

```bash
cd GrainTrail/frontend
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm install
npm run dev
```

The app runs on http://localhost:3000 and the API docs on http://localhost:8000/docs.

Login codes are not sent as SMS yet. They print in the terminal where the API runs.

## Run with Docker

Clone the repository:

```bash
git clone git@github.com:IsaacTobiko/GrainTrail.git
cd GrainTrail
```

Create the root `.env` file with secure random values:

```bash
printf "SECRET_KEY=%s\nPOSTGRES_PASSWORD=%s\nAPP_DB_PASSWORD=%s\n" \
"$(python3 -c 'import secrets; print(secrets.token_hex(32))')" \
"$(python3 -c 'import secrets; print(secrets.token_hex(16))')" \
"$(python3 -c 'import secrets; print(secrets.token_hex(16))')" > .env
```

Start the application:

```bash
docker compose up --build
```

The root `.env` file supplies the secrets required by Docker Compose. It is ignored by Git and must not be committed.

The app runs on http://localhost:3000 and the API docs on http://localhost:8000/docs.

Login codes print in the `api` service logs.

Stop the application:

```bash
docker compose down
```

To remove the database volume and all stored database data as well:

```bash
docker compose down -v
```

**Warning:** The `-v` option permanently removes the Docker database volume.

## Tests

Tests use a separate database:

```bash
sudo -u postgres psql -c "CREATE DATABASE graintrail_test OWNER graintrail;"
cd backend
source .venv/bin/activate
pytest -q
```

## Security check

Run the security check from the project root:

```bash
./scripts/security-check.sh
```

It:

1. Audits Python packages for known vulnerabilities.
2. Audits production Node.js packages.
3. Checks Git for tracked secret files.
4. Scans tracked code for possible secret values.
5. Runs the backend tests.

## Author

Isaac Tobiko

[GitHub](https://github.com/IsaacTobiko) | [LinkedIn](https://linkedin.com/in/isaactobiko/)

## License

All rights reserved.
