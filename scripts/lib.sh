# Sourced by start.sh and dev.sh: runs programs side by side, each line of their output marked with the program's name.
# Ctrl+C stops all of them.
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 1

trap 'kill 0' INT TERM

# run_labeled <name> <command...>: the command's own output, unchanged, after "[name] ".
run_labeled() {
  local name="$1"
  shift
  "$@" 2>&1 | sed -u "s/^/[$name] /" &
}
