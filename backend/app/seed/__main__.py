"""python -m app.seed: load the shared sample data into whatever repositories main.py uses.
With the mock repositories this only makes sense inside the running server (SEED_ON_START=true): a separate process forgets everything."""
from ..config import Settings
from ..container import build_container
from ..repositories.factory import default_repositories
from .loader import seed

settings = Settings.from_env()
print(seed(build_container(default_repositories(settings), settings)))
