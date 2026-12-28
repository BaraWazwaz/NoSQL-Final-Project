"""python -m app.seed [--firestore]: loads the sample data into the databases the backend is set up to use.
Redis, InfluxDB and ChromaDB always get theirs (analytics events, search index). The documents (sites, tours, bookings...) go to Firestore
(cloud, shared) only with --firestore; otherwise they live in memory for this run, just to derive the events and the index.
With the mock repositories everything is forgotten when the process ends: the server seeds itself on start (SEED_ON_START=true)."""

import sys
from dataclasses import replace

from ..config import Settings
from ..app_services import build_app_services
from ..repositories.factory import default_repositories
from ..repositories.mock import mock_repositories
from .loader import seed

settings = Settings.from_env()
real = default_repositories(settings)
memory = mock_repositories()
documents = {
    n: getattr(memory, n) for n in ("accounts", "sites", "guesthouses", "tours", "bookings", "reviews", "photos")
}

print(seed(build_app_services(replace(real, **documents), settings)))  # events and index, always
if "--firestore" in sys.argv:  # the documents; the events were written above
    print(seed(build_app_services(replace(real, analytics=memory.analytics), settings)))
