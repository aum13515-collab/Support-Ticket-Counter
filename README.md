# Support Ticket Router

A small FastAPI service that classifies incoming support tickets, computes a deterministic priority, persists them in SQLite, and exposes list/get/feedback endpoints.

## Setup

1. Create and activate a virtual environment:
   - `python -m venv .venv`
   - `.venv\Scripts\activate` on Windows
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Create a `.env` file with an LLM API key:
   - `ANTHROPIC_API_KEY=your_key_here`
   - Optional: `LLM_MODEL=claude-3-haiku-20240307`

## Run

Start the API with:

```bash
uvicorn app.main:app --reload
```

## Example curl requests

Create a ticket:

```bash
curl -X POST http://127.0.0.1:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{"customer_email":"customer@example.com","message":"My bill is wrong","is_enterprise":true,"previous_ticket_count":3}'
```

Get a ticket:

```bash
curl http://127.0.0.1:8000/tickets/<ticket_id>
```

List tickets:

```bash
curl "http://127.0.0.1:8000/tickets?category=billing&priority=High"
```

Add feedback:

```bash
curl -X POST http://127.0.0.1:8000/tickets/<ticket_id>/feedback \
  -H "Content-Type: application/json" \
  -d '{"is_correct":true,"note":"Looks right"}'
```

## AI tools used

- Placeholder: add the LLM provider, model, and any additional tools used here.

## Tech Stack

This project uses the following technologies and libraries:

- **Language:** Python 3.14
- **Web framework:** FastAPI — lightweight, async-friendly API framework used to build the HTTP endpoints.
- **ASGI server:** Uvicorn — runs the FastAPI app locally for development and demos.
- **Database / ORM:** SQLite (local file) with SQLAlchemy ORM for persistence and simple local storage.
- **Data validation:** Pydantic (used via FastAPI) for request/response models and input validation.
- **LLM client / HTTP:** httpx for calling external LLM APIs (Anthropic / OpenAI) when configured.
- **Environment:** python-dotenv for loading secrets from a `.env` file (do not commit keys).
- **Testing:** pytest for automated behavior tests.
- **Dependency management:** `requirements.txt` for pip installs.

Notes:
- The LLM key is read from environment variables (`ANTHROPIC_API_KEY` or `OPENAI_API_KEY`). Never hardcode keys.
- A deterministic, code-first priority calculation is implemented in `app/rules.py` while the LLM is used only for natural-language classification (category, sentiment, tags, suggested reply).
- For local demos the project includes a small fallback classifier when no API key is configured.

## Running Locally

Follow these steps to run the project locally on your machine.

1. Create and activate a virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. (Optional) Add LLM keys

Create a `.env` file in the project root to enable real LLM classification. Example:

```text
ANTHROPIC_API_KEY=sk-...
# or
OPENAI_API_KEY=sk-...
LLM_MODEL=claude-2.1
```

If no key is present the app uses a local keyword-based fallback classifier (used in the demo).

4. Start the server

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

Open: http://127.0.0.1:8001/docs

Add `--reload` during development if you want automatic reloads:

```bash
\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

5. Open the API docs

Open http://127.0.0.1:8001/docs in your browser to view and exercise endpoints.

6. Example requests

cURL:

```bash
curl -sS -X POST http://127.0.0.1:8001/tickets \
   -H "Content-Type: application/json" \
   -d '{"customer_email":"user@example.com","customer_name":"User","message":"Test ticket","is_enterprise":false,"previous_ticket_count":0}'
```

Python one-liner:

```bash
python -c "import json,urllib.request; data=json.dumps({'customer_email':'user@example.com','customer_name':'User','message':'Test ticket','is_enterprise':False,'previous_ticket_count':0}).encode(); req=urllib.request.Request('http://127.0.0.1:8001/tickets', data=data, headers={'Content-Type':'application/json'}); print(urllib.request.urlopen(req).read().decode())"
```

7. Run tests

```bash
\.venv\Scripts\python.exe -m pytest -q
```

8. Troubleshooting

- If the port is already in use, find and stop the process (PowerShell):

```powershell
netstat -ano | findstr :8001
Get-Process -Id <PID> | Stop-Process
```

- Check server logs in the terminal running `uvicorn` for classification/fallback messages (lines like `[llm_client:fallback]`).

If you want I can also add a short script to launch the server and run a smoke-test POST automatically.
