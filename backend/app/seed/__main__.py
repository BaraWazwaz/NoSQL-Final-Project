"""python -m app.seed [--firestore]: loads the sample data into Redis, InfluxDB and ChromaDB, whichever the backend is set up to use.
Firestore (cloud, shared) is left out unless --firestore is given; the documents then only live in memory, so this is for the databases' own data.
With the mock repositories everything is forgotten when the process ends: the server seeds itself on start (SEED_ON_START=true)."""

import os
import sys

if "--firestore" not in sys.argv:
    os.environ.pop("FIRESTORE_PROJECT_ID", None)  # before the repositories are chosen

from ..config import Settings  # noqa: E402
from ..app_services import build_app_services  # noqa: E402
from ..repositories.factory import default_repositories  # noqa: E402
from .loader import seed  # noqa: E402

settings = Settings.from_env()
print(seed(build_app_services(default_repositories(settings), settings)))
