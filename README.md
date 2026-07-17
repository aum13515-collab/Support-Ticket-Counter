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
