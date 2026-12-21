#!/usr/bin/env bash
# Wrapper: collection logic lives in collect_context.py.
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$script_dir/collect_context.py" "$@"
