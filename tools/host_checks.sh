#!/usr/bin/env bash
# Host checks for this repository on macOS or Linux, in the order README.md
# ("Build and test") describes them. Nothing here builds, signs or installs an
# app, and nothing talks to a real network: the tests use public test vectors.
#
#   tools/host_checks.sh                 # every stage
#   tools/host_checks.sh rust python     # only the named stages
#
# Stages: rust (cargo test, then the host libraries the other stages load),
# flutter (pub get, analyze and test in the three packages and two apps),
# python (pytest over tests/).
#
# Environment:
#   PYTHON                           interpreter for the python stage (default python3)
#   FCW_ALLOW_MISSING_NODE_TOOLS=1   skip, instead of fail, the two suites that
#                                    need a local anvil or bitcoind
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

case "$(uname -s)" in
  Darwin) lib_ext=dylib ;;
  Linux) lib_ext=so ;;
  *)
    echo "host_checks.sh supports macOS and Linux; on Windows follow README.md" >&2
    exit 2
    ;;
esac

stages=("$@")
if [ "${#stages[@]}" -eq 0 ]; then
  stages=(rust flutter python)
fi
for stage in "${stages[@]}"; do
  case "$stage" in
    rust | flutter | python) ;;
    *)
      echo "unknown stage: $stage (expected rust, flutter or python)" >&2
      exit 2
      ;;
  esac
done

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

step() {
  printf '\n== %s\n' "$*"
}

export WALLET_FFI_PATH="$root/target/debug/libwallet_ffi.$lib_ext"
export VAULT_FFI_PATH="$root/target/debug/libvault_ffi.$lib_ext"

require_host_libraries() {
  if [ ! -f "$WALLET_FFI_PATH" ] || [ ! -f "$VAULT_FFI_PATH" ]; then
    echo "host libraries are missing; run the rust stage first" >&2
    exit 1
  fi
}

for stage in "${stages[@]}"; do
  case "$stage" in
    rust)
      step "cargo test --workspace --locked"
      cargo test --workspace --locked
      step "host libraries, as shipped (no test exports)"
      cargo build --locked -p wallet_ffi -p vault_ffi
      step "host libraries with the test-only exports, in target/test-fixtures"
      cargo build --locked -p wallet_ffi -p vault_ffi --features test-fixtures \
        --target-dir target/test-fixtures
      step "reference oracle"
      cargo build --release --locked -p reference_oracle
      ;;
    flutter)
      require_host_libraries
      FCW_JOURNEY_WALLET_FFI_SHA256="$(sha256_of "$WALLET_FFI_PATH")"
      export FCW_JOURNEY_WALLET_FFI_SHA256
      for dir in packages/public_models packages/design_system packages/qr_ui \
        apps/wallet apps/vault; do
        step "flutter pub get, analyze, test in $dir"
        (cd "$dir" && flutter pub get && flutter analyze && flutter test)
      done
      ;;
    python)
      require_host_libraries
      step "pytest tests"
      "${PYTHON:-python3}" -m pytest tests -q
      ;;
  esac
done

printf '\nhost checks finished: %s\n' "${stages[*]}"
