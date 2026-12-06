#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ${SSYN_PRIVATE_WSL:-} != 1 ]]; then echo 'Use BUILD_LINUX_WSL.bat for isolated provisioning; native Linux requires a dedicated build environment with dependencies already provided.'; exit 1; fi
exec python3 build_local.py linux "$@"
