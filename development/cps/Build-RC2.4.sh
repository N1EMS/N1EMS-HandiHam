#!/usr/bin/env bash
# Compatibility entry point for old local build instructions.
set -euo pipefail
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/Build-RC2.5.sh" "$@"
