# Sourced by the other scripts: puts every line of backend/.env into the environment (Windows line endings are fine).
[ -f .env ] && { set -a; . <(tr -d '\r' < .env); set +a; }
