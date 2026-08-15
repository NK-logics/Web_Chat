# Chat With Website

A production-structured Retrieval-Augmented Generation (RAG) application that lets you
have a conversation with the content of any website. Paste a URL, and ask questions
about it — answers are grounded in the page's actual content, with sources shown.

Rebuilt from a single-file `app.py` prototype into a proper two-service architecture:
a stateless **FastAPI** backend that does all the RAG work, and a **Streamlit** frontend
that's a thin UI client over it.

## Why this architecture

The original prototype mixed UI code, LLM calls, and vector store logic in one
`app.py`. That's fine for a demo, but it can't be tested, can't be reused by another
client (mobile app, CLI, another frontend), and can't scale the UI and the inference
workload independently. Splitting it into an API + UI is the standard way this kind
of project looks in production:

```
chat-with-website/
├── backend/                  # FastAPI service — all the actual logic
│   ├── app/
│   │   ├── main.py           # app factory, middleware, router wiring
│   │   ├── core/              # config, logging, exceptions
│   │   ├── api/routes/        # HTTP layer only (thin — validates, delegates, maps errors)
│   │   ├── schemas/           # pydantic request/response contracts
│   │   ├── models/            # internal domain objects (ChatSession)
│   │   ├── services/          # the actual business logic (ingestion, RAG, sessions)
│   │   └── utils/             # small stateless helpers (URL validation)
│   ├── tests/                 # pytest, fully mocked — no live API/network needed
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/                  # Streamlit UI — presentation only, no business logic
│   ├── streamlit_app.py
│   ├── api_client.py          # thin HTTP client to the backend
│   ├── config.py
│   ├── requirements.txt
│   └── Dockerfile
└── docker-compose.yml
```

Each service has a single job. The API layer (`api/routes`) never touches LangChain
directly — it validates input, calls a service function, and maps domain exceptions to
HTTP status codes. All the actual RAG logic lives in `services/`, decoupled from FastAPI,
so it's independently testable and reusable.

## Key design decisions (and why)

**LCEL instead of the old `create_history_aware_retriever` / `create_retrieval_chain`
helpers.** The original prototype used those. I checked against the latest LangChain
(1.3.x) and `langchain.chains` — the module those helpers lived in — no longer exists
at all. Modern LangChain is built around LCEL (`prompt | llm | parser`), so
`services/rag_service.py` composes the pipeline manually: condense the question using
chat history → retrieve chunks → generate a grounded answer. This is also more
transparent than the old black-box chain helpers.

**FastEmbed instead of OpenAI/sentence-transformers for embeddings.** You don't have
an OpenAI key, and Groq doesn't serve an embeddings endpoint. Rather than pull in the
usual `sentence-transformers` + `torch` combo (multiple GB of dependencies, GPU-oriented,
slow cold start), embeddings run locally via **FastEmbed** — an ONNX Runtime-based
library. Same idea (local, free, no API key, no rate limits), but ~50MB of dependencies
instead of several GB, no CUDA, and it starts fast in a container. Only the final
answer-generation call goes out to an external API (Groq).

**Groq for the LLM.** Free tier, fast inference (`llama-3.3-70b-versatile` by default),
OpenAI-compatible-ish interface via `langchain-groq`.

**Sessions are in-memory, per-process, with TTL eviction**, keyed by a `session_id`
returned from `/ingest`. This matches the scope of the project (single-instance
deployment). `services/session_service.py` is the one place you'd swap in Redis if you
needed to scale to multiple backend replicas — nothing else in the codebase would need
to change, since routes only ever talk to `SessionStore`, never to a dict directly.

**Ephemeral per-session vector stores**, not one shared collection. Each `/ingest` call
creates its own in-memory Chroma collection, so different users' website content never
leaks into each other's retrieval results.

**Basic SSRF guard** (`utils/url_validator.py`) rejects `localhost` and private/loopback
IPs before any outbound request is made — since this endpoint takes an arbitrary
user-supplied URL and fetches it server-side, that's a real hardening consideration, not
paranoia.

## Getting a free Groq API key

1. Go to https://console.groq.com/keys
2. Sign up (free) and create an API key
3. Put it in `backend/.env` as `GROQ_API_KEY=...`

No credit card, no OpenAI key needed anywhere in this project.

## Running locally (without Docker)

```bash
# 1. Backend
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # then edit .env and add your GROQ_API_KEY
uvicorn app.main:app --reload

# 2. Frontend (in a second terminal)
cd frontend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

- Backend: http://localhost:8000 (interactive docs at `/docs`)
- Frontend: http://localhost:8501

The first ingest request will take a few extra seconds the very first time — FastEmbed
downloads the embedding model (~130MB) from Hugging Face and caches it locally
(`~/.cache/fastembed` by default). Every request after that is fast.

## Running with Docker

```bash
cp backend/.env.example backend/.env   # add your GROQ_API_KEY
docker compose up --build
```

- Frontend: http://localhost:8501
- Backend: http://localhost:8000/docs

## API

| Method | Endpoint                       | Description                                   |
|--------|---------------------------------|------------------------------------------------|
| GET    | `/api/v1/health`                | Liveness/readiness check                       |
| POST   | `/api/v1/ingest`                | `{"url": "..."}` → indexes a site, returns `session_id` |
| POST   | `/api/v1/chat`                  | `{"session_id": "...", "message": "..."}` → grounded answer + sources |
| GET    | `/api/v1/chat/{session_id}/history` | Full chat history for a session          |

Full interactive schema at `/docs` (Swagger) once the backend is running.

## Testing

```bash
cd backend
pip install -r requirements.txt pytest
pytest -v
```

The test suite mocks the LLM (`FakeListChatModel`) and embeddings (a deterministic
fake), so it runs fully offline — no Groq key or internet access required to run CI.
It covers: health check, malformed URLs, the SSRF guard, ingestion failure handling,
a full ingest→chat→history round trip, and missing-session handling.

I validated the real (non-mocked) path manually — booting the FastAPI server with
`uvicorn` and the Streamlit app with `streamlit run`, and confirming they start cleanly
and talk to each other. I don't have a Groq key on hand here, so **before you put this
on your resume, run it end-to-end yourself with your own key against 3–4 different real
websites** (a docs page, a blog post, a news article, something with lots of prose) —
that's the one step I can't do for you, and interviewers will ask "did you actually run
this?" You want the honest answer to be yes.

## Things worth mentioning in an interview about this project

- Why LCEL over the deprecated chain helpers, and that you checked the current
  LangChain API surface rather than copying a tutorial from 2024.
- The embeddings tradeoff (FastEmbed/ONNX vs. torch-based) and why it matters for
  container size and cold-start time in production.
- Why sessions are in-memory now and what the migration path to Redis looks like.
- The SSRF consideration on the ingest endpoint.
- That the service layer is unit-testable independent of FastAPI, and the routes layer
  is intentionally thin.

## Known limitations / good next steps

- Sessions don't survive a backend restart (in-memory). Fine for a resume project;
  mention Redis as the production fix.
- `WebBaseLoader` doesn't execute JavaScript, so heavily JS-rendered sites (SPAs) may
  return little or no text. A Playwright-based loader is the fix if you want to extend it.
- No auth on the API — add an API key or OAuth2 dependency before exposing this publicly.
- No rate limiting — add `slowapi` or a gateway-level limiter if deployed publicly, since
  Groq's free tier has its own rate limits you'll want to protect.



# Chat With Website

A Retrieval-Augmented Generation (RAG) application that allows users to
chat with the content of a website.

The application uses a FastAPI backend for website ingestion, embeddings,
vector search and LLM-based answer generation, with a Streamlit frontend
for the user interface.

## Architecture

```text
                    ┌─────────────────────┐
                    │      Streamlit      │
                    │      Frontend       │
                    │      :8501          │
                    └──────────┬──────────┘
                               │ HTTP
                               ▼
                    ┌─────────────────────┐
                    │       FastAPI       │
                    │       Backend       │
                    │       :8000         │
                    └──────────┬──────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
        WebBaseLoader      FastEmbed          Groq
              │                │                │
              ▼                ▼                ▼
           Chunking          Chroma             LLM
              │             Vector Store         │
              └────────────────┬────────────────┘
                               ▼
                         RAG Response
