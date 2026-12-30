#!/usr/bin/env bash
# Compatibility entry point for existing local build instructions.
set -euo pipefail
exec bash "$(dirname -- "${BASH_SOURCE[0]}")/Build-RC2.6.sh" "$@"
