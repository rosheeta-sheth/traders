"""Create (or verify) each trader's Qdrant collection.

The researcher's memory server (backend/mcp_servers.py::_memory_server) creates
its collection lazily on first write when QDRANT_URL is set, so running this
script isn't required - but it's a fast way to confirm connectivity and
inspect what's stored before the trading floor is running.

Usage:
    pip install -r memory/requirements.txt
    python memory/qdrant_setup.py                 # create/verify collections for all 4 traders
    python memory/qdrant_setup.py --status         # just report collection status, create nothing

Requires QDRANT_URL (and QDRANT_API_KEY if your instance needs one) in the
environment or a .env file at the project root.
"""
import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)

TRADER_NAMES = ["warren", "george", "ray", "cathie"]
# Must match backend/mcp_servers.py's QDRANT_EMBEDDING_MODEL default.
DEFAULT_EMBEDDING_MODEL = os.getenv("QDRANT_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
# all-MiniLM-L6-v2 produces 384-dim vectors; update this if you change the model.
VECTOR_SIZE = int(os.getenv("QDRANT_VECTOR_SIZE", "384"))


def _client():
    from qdrant_client import QdrantClient

    url = os.getenv("QDRANT_URL")
    if not url:
        print("QDRANT_URL is not set - nothing to do. The trading floor will fall back", file=sys.stderr)
        print("to the built-in libsql memory server instead. See memory/README.md.", file=sys.stderr)
        sys.exit(1)
    return QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY") or None)


def collection_name(trader: str) -> str:
    return f"trader-{trader}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--status", action="store_true", help="Only report status; don't create anything.")
    args = parser.parse_args()

    from qdrant_client.models import Distance, VectorParams

    client = _client()
    existing = {c.name for c in client.get_collections().collections}

    for trader in TRADER_NAMES:
        name = collection_name(trader)
        if name in existing:
            count = client.count(name).count
            print(f"[ok]      {name}: exists, {count} point(s)")
            continue

        if args.status:
            print(f"[missing] {name}: not yet created")
            continue

        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )
        print(f"[created] {name}")


if __name__ == "__main__":
    main()
