# DRAFT DECISIONS
Stack & approach: I Used FastAPI, SQLAlchemy and SQLite and python-dotenv for config via environment variables.

Kept the LLM narrow — just category, sentiment, abuse checks, tags, and reply drafts.One LLM call per ticket, then a simple function handles priority.

the designing and organizing could be better

i think i will like to add the login,authentication features and obviously making it live