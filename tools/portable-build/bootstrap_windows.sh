#!/usr/bin/env bash
# Runs only inside the project's private MSYS2 instance.
set -euo pipefail
export LC_ALL=C
packages=(git mingw-w64-clang-x86_64-clang mingw-w64-clang-x86_64-lld mingw-w64-clang-x86_64-llvm mingw-w64-clang-x86_64-llvm-tools mingw-w64-clang-x86_64-crt mingw-w64-clang-x86_64-headers mingw-w64-clang-x86_64-cmake mingw-w64-clang-x86_64-ninja mingw-w64-clang-x86_64-python mingw-w64-clang-x86_64-pkgconf mingw-w64-clang-x86_64-sdl3)
# Use a per-stage config, never rewrite pacman.conf or its managed mirrorlists.
prepare_config() {
  local original=$1 dir=$2
  printf '%s\n' 'Server = https://repo.msys2.org/mingw/$repo/' 'Server = https://mirror.umd.edu/msys2/mingw/$repo/' 'Server = https://ftp2.osuosl.org/pub/msys2/mingw/$repo/' > "$dir/mingw"
  printf '%s\n' 'Server = https://repo.msys2.org/msys/$arch/' 'Server = https://mirror.umd.edu/msys2/msys/$arch/' 'Server = https://ftp2.osuosl.org/pub/msys2/msys/$arch/' > "$dir/msys"
  # Preserve signature policy, cache, repositories, and all other options.
  awk -v d="$dir" '
    /^[[:space:]]*Include[[:space:]]*=[[:space:]]*\/etc\/pacman.d\/mirrorlist.mingw[[:space:]]*$/ {print "Include = " d "/mingw"; m++; next}
    /^[[:space:]]*Include[[:space:]]*=[[:space:]]*\/etc\/pacman.d\/mirrorlist.msys[[:space:]]*$/ {print "Include = " d "/msys"; s++; next}
    {print}
    END {if(!m || !s) exit 5}
  ' "$original" > "$dir/pacman.conf"
}
retry_download() {
  local logfile=$1; shift
  local attempt rc codes
  for attempt in 1 2 3; do
    printf 'Pacman attempt %s/3 (existing cache retained)\n' "$attempt"
    # Capture full output without losing pacman exit status.
    if "$@" 2>&1 | tee "$logfile"; then return 0
    else codes=("${PIPESTATUS[@]}"); rc=${codes[0]}; (( rc != 0 )) || return 8; fi
    # Never retry signature/integrity, dependency or other non-network failures.
    if grep -Eiq 'invalid or corrupted package|invalid signature|unknown trust|could not be verified|signature.*(invalid|unknown trust)|conflicting files' "$logfile"; then return "$rc"; fi
    if ! grep -Eiq 'failed retrieving file|failed to retrieve some files|failed to synchronize all databases.*(download|retriev)|Operation too slow|Could not resolve host|Connection timed out|Failed to connect|Connection reset' "$logfile"; then return "$rc"; fi
    (( attempt < 3 )) || return "$rc"
    printf 'Transient download failure (exit %s); retrying without clearing cache.\n' "$rc"
    sleep "$((attempt*3))"
  done
}
main() {
  local stage=${1:?stage required} missing=0 p tool
  case "$stage" in upgrade|install|verify) ;; *) echo "Unknown stage: $stage"; return 2 ;; esac
  [[ ${MSYSTEM:-} == CLANG64 ]] || { echo 'Wrong MSYS2 environment'; return 2; }
  if [[ $stage == verify ]]; then
    pacman -Q "${packages[@]}"
    for tool in /usr/bin/git.exe /clang64/bin/clang.exe /clang64/bin/clang++.exe /clang64/bin/cmake.exe /clang64/bin/ninja.exe /clang64/bin/python.exe /clang64/bin/llvm-objdump.exe /clang64/bin/llvm-windres.exe; do
      [[ -x "$tool" ]] || { echo "Missing local tool: $tool"; return 3; }
      "$tool" --version
    done
    return
  fi
  local work
  work=$(mktemp -d /tmp/ssyn-pacman.XXXXXX)
  # Expand now: a function-local variable must not be referenced after return.
  trap "rm -rf -- '$work'" EXIT
  prepare_config /etc/pacman.conf "$work"
  printf 'Direct MSYS2 mirrors (no geo redirect):\n'; cat "$work/mingw" "$work/msys"
  if [[ $stage == upgrade ]]; then
    retry_download "$work/attempt.log" pacman --config "$work/pacman.conf" -Syu --noconfirm
  else
    printf 'MSYSTEM=%s\nPATH=%s\n' "${MSYSTEM:-}" "$PATH"
    for p in "${packages[@]}"; do
      printf 'Checking package: %s\n' "$p"
      if ! pacman --config "$work/pacman.conf" -Si "$p" >/dev/null; then
        printf 'Package unavailable: %s\n' "$p" >&2; missing=1
      fi
    done
    (( missing == 0 )) || return 4
    retry_download "$work/attempt.log" pacman --config "$work/pacman.conf" -S --needed --noconfirm "${packages[@]}"
  fi
}
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then main "$@"; fi
