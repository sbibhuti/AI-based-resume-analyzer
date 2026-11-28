# CareerForge

CareerForge is an explainable resume analyzer and skill-gap trainer. The first vertical slice accepts a PDF or DOCX resume, creates a target job, runs deterministic normalized skill matching, and renders a transparent score breakdown with a learning roadmap.

## Run locally

1. Copy `.env.example` to `.env` and fill in production secrets when needed.
2. Start the API: `cd backend`, create a virtual environment, run `pip install -r requirements.txt`, apply migrations with `alembic upgrade head`, then run `uvicorn app.main:app --reload --port 8000`.
3. Start the web app in a second terminal: `cd frontend`, run `npm install`, then `npm run dev`.
4. Open `http://localhost:3000`. API docs are at `http://localhost:8000/docs`.

## Run with Docker

`docker compose up --build`

The compose file includes PostgreSQL with pgvector, Redis with AOF persistence, the FastAPI service, a dedicated Celery worker, and the Next.js service. The API and worker run `alembic upgrade head` before starting. Analysis work is dispatched durably through Redis and processed by Celery with late acknowledgements and worker-loss rejection. SQLite is the default local driver; Docker uses PostgreSQL. Create future revisions with `alembic revision --autogenerate -m "describe change"`.

## Architecture

- `frontend/src/app/page.tsx`: responsive upload and result workflow.
- `frontend/src/lib/api.ts`: typed REST client.
- `backend/app/services/document_parser.py`: PDF/DOCX extraction boundary.
- `backend/app/services/skill_matcher.py`: canonical aliases and explainable exact/partial/missing classification.
- `backend/app/services/scoring.py`: configurable weighted score calculation.
- `backend/app/api/`: REST contracts for auth, resumes, jobs, and analysis.

Authentication uses Argon2 password hashes and short-lived JWTs in an HTTP-only, SameSite cookie named `careerforge_session`. Browser API calls use `credentials: include`; tokens are never placed in local storage. Set `JWT_SECRET` to a long random value and `COOKIE_SECURE=true` behind HTTPS in production.

API rate limiting is Redis-backed and shared across instances. Defaults are 10 requests/minute for login and registration, 20 for uploads and interview APIs, 10 for analysis APIs, and 120 for other routes. Responses include `X-RateLimit-*` headers; exceeded requests receive `429` with `Retry-After`. Set `RATE_LIMIT_ENABLED=false` only for isolated local testing.

Resume extraction uses `backend/app/ai/client.py` as its provider boundary. When `OPENAI_API_KEY` is configured, uploads request strict JSON Schema output and validate it with `ResumeExtraction`; malformed output is retried once and rejected with a safe error. Without a key, raw text is persisted with extraction status `pending` rather than a fabricated result.

To configure a real provider, copy `.env.example` to `.env`, set `OPENAI_API_KEY` to your provider key, and optionally set `OPENAI_BASE_URL` for an OpenAI-compatible service. Never commit `.env`. Check `GET /api/provider/status` for non-secret configuration details; it never returns the key.

Additional authenticated APIs are available for queued analysis (`POST /api/analysis/jobs`, `GET /api/analysis/jobs/{id}`), structured interview generation (`POST /api/interviews/generate`), roadmap progress (`GET/PATCH /api/roadmaps`), and analysis history (`GET /api/analysis`).

No fake LLM result is used in this slice. Future production hardening includes migration review in CI, rate limiting, and a durable worker queue.
