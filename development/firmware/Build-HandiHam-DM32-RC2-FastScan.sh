#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2027 Jason M. Valley (HandiHam)
# Isolated development branch CI integration. The release branch is unchanged.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mode=""
if [[ "${1:-}" == --test-only ]]; then mode=--host-only; shift; fi
[[ $# == 0 ]]
exec bash "$here/aurora-voyager/Build-Aurora-Voyager.sh" ${mode:+"$mode"}
