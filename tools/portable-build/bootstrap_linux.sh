#!/bin/bash
set -euo pipefail
root="$1"; jobs="$2"; cores="$3"
# Only run in private imported WSL instance, not an existing user's distro.
case "${WSL_DISTRO_NAME:-}" in SSYN007B-*) ;; *) echo 'Refusing to install outside the dedicated SSYN WSL distro'; exit 1;; esac
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
export DEBIAN_FRONTEND=noninteractive
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV CC CXX CFLAGS CXXFLAGS LDFLAGS CMAKE_PREFIX_PATH PKG_CONFIG_PATH GIT_DIR GIT_WORK_TREE || true
export HOME=/root
if [ ! -e /root/.ssyn-deps-v1 ]; then
  apt-get update
  apt-get install -y --no-install-recommends ca-certificates git cmake ninja-build build-essential pkg-config libgtk-3-dev libgl-dev libxrandr-dev xvfb xauth python3 python3-venv file
  touch /root/.ssyn-deps-v1
fi
if [ ! -x /root/ssyn-venv/bin/python ]; then python3 -m venv --without-pip /root/ssyn-venv; fi
export SSYN_PRIVATE_WSL=1
exec /root/ssyn-venv/bin/python -I "$root/build_local.py" linux --jobs "$jobs" --cores "$cores"
