# DRAFT DECISIONS

- Stack chosen: Python + FastAPI for a quick API surface, SQLAlchemy + SQLite for local persistence without external database setup, and python-dotenv for environment-driven configuration.
- The LLM is used only for category, sentiment, abuse detection, tags, and draft reply generation. Priority calculation, enterprise override, and the rule that removes abusive replies are kept in application code because those rules are deterministic and easier to audit.
- The design uses a single LLM call per new ticket and a deterministic pure function for priority computation. This is intentionally simpler than trying to make the LLM decide the final severity.
- Trade-offs made for time: no authentication, no rate limiting, no user accounts, and no production-grade observability or migrations. If the LLM fails, the API returns a 502 with a clear error message rather than crashing.
- Before production, I would add auth, logging/metrics for LLM calls, prompt versioning, a human review queue for ambiguous tickets, stronger deduplication, and better retry/circuit-breaker behavior.
