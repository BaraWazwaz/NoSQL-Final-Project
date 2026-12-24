from .loader import build_container, seed
import sys

print(seed(build_container(), do_reset="--reset" in sys.argv))
