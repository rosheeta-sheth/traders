# Memory

This folder holds everything related to the researcher agents' persistent,
per-trader memory - the layer that lets a trader recall companies, catalysts,
and conditions it has researched before, across runs.

There are two backends. Which one is used is decided automatically at runtime
by `backend/mcp_servers.py::_memory_server()`, based on whether `QDRANT_URL`
is set:

## 1. Qdrant (semantic memory) - used when `QDRANT_URL` is set

Each trader gets its own Qdrant collection (`trader-warren`, `trader-george`,
`trader-ray`, `trader-cathie`), storing free-text notes as vector embeddings so
the researcher can ask "have I seen something like this before?" and get
semantically similar results back, not just exact keyword matches.

Setup:

```bash
# 1. Run a local Qdrant instance (or use Qdrant Cloud and skip this)
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant

# 2. Point the app at it in your .env (see .env.example at the project root)
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=            # only needed for Qdrant Cloud / secured instances

# 3. (optional) create/verify the four collections up front
pip install -r memory/requirements.txt
python memory/qdrant_setup.py
```

The MCP server used is the official `mcp-server-qdrant` (run via `uvx`, no
local install needed). The embedding model defaults to
`sentence-transformers/all-MiniLM-L6-v2` (384-dim, cosine distance) - override
with `QDRANT_EMBEDDING_MODEL` in `.env` if you change it, and update
`QDRANT_VECTOR_SIZE` in `memory/qdrant_setup.py`'s environment to match.

## 2. libsql knowledge graph (fallback) - used when `QDRANT_URL` is unset

This is the project's original memory backend: `mcp-memory-libsql`, storing an
explicit entity/relationship graph per trader in `memory/<name>.db` (created
automatically the first time that trader's researcher runs). These `.db` files
are runtime state, not source, so they're git-ignored - see the root
`.gitignore`.

This path requires no external services, which is why it's the default when
Qdrant isn't configured - the project still runs out of the box.

## Choosing between them

Qdrant is the better fit for this project's "was there a similar catalyst
before" recall pattern, since it ranks by similarity rather than requiring an
exact match. The libsql graph is better if you want explicit, inspectable
facts and relations (e.g. "Company X → announced → Product Y"). You can switch
between them at any time just by setting or unsetting `QDRANT_URL`; nothing
else needs to change. Existing memory in one backend does not automatically
migrate to the other.

## What's committed here vs. generated at runtime

- Committed: `README.md`, `qdrant_setup.py`, `requirements.txt` (this file and
  its neighbors).
- Not committed (git-ignored): `*.db` files (libsql per-trader memory) and any
  local Qdrant data directory if you run Qdrant with a bind-mounted volume
  under this folder.
