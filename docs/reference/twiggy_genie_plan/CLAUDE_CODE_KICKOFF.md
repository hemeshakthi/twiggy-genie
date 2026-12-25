# Paste this into Claude Code, inside a new empty public repo
Copy docs/, scripts/ and the dataset (into dataset/) there first.

---
Read docs/AUDIT.md, docs/ARCHITECTURE.md, docs/BUILD_PLAN.md and dataset/README.md. Where they disagree with the official brief, the brief wins; tell me.

Stack: Python, FastAPI, SQLAlchemy, PostgreSQL, official MCP Python SDK (Streamable HTTP, stateless), React + TypeScript + Vite served by the same service. Check current package versions and pin them.

Build one gate at a time from BUILD_PLAN.md, starting with gate 1. For each gate:
1. Write the code and its tests, run them, show me the real output.
2. Explain the important files in plain language and ask me one question to check I understood.
3. Commit with a clear message, then wait for me.

Rules: no placeholder data, fake success or dead buttons. Safety, price and authorisation are decided in server code. Never send restaurant descriptions to a model or MCP client. Never invent metrics. Say what you could not verify. Do not add infrastructure that the architecture does not list without asking.
