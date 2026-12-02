# GrainTrail

Follow your grain from the border to the buyer.

GrainTrail is a deal tracker for maize brokers and buyers at the Kenya and Tanzania border. Log each deal, record grain quality, track every load from the border to the buyer, and keep payment records in one place. Built with FastAPI and Next.js.

## Why it exists

At border yards, maize moves fast and on trust. A load stopped over moisture, missing papers or overloading can wipe out a broker's whole margin. Buyers wait for hours without knowing where their truck is. Payments and quality disputes are settled by phone call and memory. GrainTrail gives every deal one shared record that all sides can trust.

## Status

Work in progress. It runs locally and is not hosted.

Built:

- Phone number and OTP login, with limits on code requests and wrong guesses
- Roles: broker, buyer, seller, transporter
- Deals with stages: negotiating, agreed, in transit, delivered, paid, cancelled
- Brokers add a seller or buyer to a deal by phone number
- Loads (trucks) on a deal, with the full status flow and a driver assigned by phone number
- Stopped loads with a reason and estimated cost
- A broker dashboard, a transporter dashboard and a deal page
- Automated tests for auth, deals and loads

Not built yet: moisture readings, documents, payments, ID checks, ratings, the AI features and USSD.

## What it does

This is the full plan. See Status above for what is built.

**Deals**

- Create a deal with buyer, seller, bags, price per bag and quality grade
- Moisture readings with photos attached to every load
- Document checklist per load: phytosanitary certificate, certificate of origin and cess
- A load cannot be marked cleared until every required document is ticked

**Load trail**

- Status flow: ordered, loading, weighed, cleared, in transit, delivered, closed
- A stopped state with the reason and estimated cost
- SMS update to the buyer at every step
- Live truck position on a map

**Trust and identity**

- Phone number and OTP login
- Three verification tiers: OTP, ID upload with OCR, and live selfie with face match and liveness check
- Admin review queue for low confidence cases
- Ratings after every deal and a trust score for each user
- Full audit log of status, payment and verification actions

**Payments**

- Deposit and balance records with M-Pesa references
- Escrow that holds the deposit and releases the balance when delivery is confirmed

**AI and ML**

- Claude assistant: send "Deal 12 weighed, moisture 14%" and the deal updates, in English or Swahili
- Document checker: reads a certificate photo, extracts the fields and flags what is missing
- Stop risk model: scores how likely a load is to be stopped
- Price forecast: predicts border maize prices
- Trust score model: estimates default risk from deal history

**Feature phone access**

- USSD menu to check a deal, update a status and see today's prices

## Tech stack

| Layer     | Tools                                                                   |
| --------- | ----------------------------------------------------------------------- |
| Frontend  | Next.js, TypeScript, Tailwind CSS                                       |
| Backend   | FastAPI, SQLAlchemy, Alembic, Pydantic                                  |
| Data      | PostgreSQL, Redis, MinIO                                                |
| Jobs      | Celery                                                                  |
| AI and ML | Claude API, scikit-learn, XGBoost, Prophet, InsightFace, OpenCV, MLflow |
| Messaging | Africa's Talking (SMS and USSD)                                         |
| Payments  | M-Pesa Daraja                                                           |
| Tooling   | Docker Compose, pytest, GitHub Actions                                  |

## Architecture

```
Next.js  ->  FastAPI  ->  PostgreSQL
                |-------> Redis (OTP, rate limits, live updates)
                |-------> MinIO (private ID and grain images)
                |-------> Celery workers (SMS, OCR, face match, scoring)
                |-------> Claude API
                |-------> Africa's Talking, M-Pesa Daraja
```

Models load once at startup and are served from the same API.

## What's simulated

This is a portfolio project, so some parts are faked on purpose:

- Payments use the M-Pesa Daraja sandbox. No real money moves.
- Truck positions come from a script, not real GPS.
- ID checks are not matched against IPRS or NIDA.
- The stop risk and trust models are trained on data I generated from rules in `docs/`.
- The price forecast uses public maize price data.
- SMS codes print in the server log until Africa's Talking is connected.

## Security

In place:

- OTP rate limits: 3 codes per number per 10 minutes, and 5 wrong guesses per code
- Short lived JWTs (30 minutes)
- JWTs in httpOnly cookies
- Cookie is `secure=False` for localhost. Set it to `True` over HTTPS.
- Role checks on deals and loads
- Pydantic validation on all input
- Secrets kept in environment files, never committed

Planned:

- Audit log for sensitive actions
- Private encrypted storage for identity images, deleted after verification
- Consent screen before any ID or selfie capture

## Project structure

```
backend/    FastAPI app, models, routers, services, tests
frontend/   Next.js app
docs/       Design documents
```

Full design: [docs/DESIGN.md](docs/DESIGN.md)

## Run locally

You need Python 3.12 or newer, Node.js 20 or newer, and PostgreSQL 16 or newer.

Create the database:

```bash
sudo -u postgres psql -c "CREATE USER graintrail WITH PASSWORD 'graintrail';"
sudo -u postgres psql -c "CREATE DATABASE graintrail OWNER graintrail;"
```

Backend:

```bash
git clone git@github.com:IsaacTobiko/GrainTrail.git
cd GrainTrail/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `backend/.env`:

```
DATABASE_URL=postgresql+psycopg://graintrail:graintrail@localhost:5432/graintrail
SECRET_KEY=replace-with-a-long-random-string
```

Then run the migrations and start the API:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend, in a second terminal:

```bash
cd frontend
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm install
npm run dev
```

The app runs on http://localhost:3000 and the API docs on http://localhost:8000/docs.

Login codes are not sent as SMS yet. They print in the terminal where the API runs.

## Tests

Tests use a separate database:

```bash
sudo -u postgres psql -c "CREATE DATABASE graintrail_test OWNER graintrail;"
cd backend
source .venv/bin/activate
pytest -q
```

## Author

Isaac Tobiko
[GitHub](https://github.com/IsaacTobiko) | [LinkedIn](https://linkedin.com/in/isaactobiko/)

## License

All rights reserved.
