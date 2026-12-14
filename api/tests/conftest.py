import os

# src.config requires these at import time; nothing in the unit tests connects.
os.environ.setdefault("ATTRIBUTION_QUEUE_URL", "redis://localhost:6379")
os.environ.setdefault("CACHE_URL", "redis://localhost:6379")
