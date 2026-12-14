# Python host tests

These tests drive the Rust cores through their C ABI, check the UR / CBOR protocol code and exercise the release tools. They run on the build host; none of them needs a phone. All keys and addresses are public test vectors (BIP-39 `abandon … about`, Trezor vectors) or Anvil default accounts, and nothing here connects to a public network.

`tools/host_checks.sh` runs everything below in order on macOS and Linux.

## What each suite needs

| Suites | Needs |
|---|---|
| `tests/protocol/`, `tests/release_checks/`, `tests/test_nfc_*.py`, `tests/integration/test_g5_*`, `test_okx_pairing_profile.py` | Python packages and the Rust toolchain (several call `cargo test`). Two release-check files skip without an Android SDK (see below) |
| `tests/integration/test_fcw_core_wallet_first_qr_e2e.py`, `test_h1_nfc_ffi.py` | the host libraries as shipped |
| `tests/integration/test_g3_*`, `test_g4_*`, `test_g6_*`, `test_g7_*`, `test_h2_*` | the host libraries built with the `test-fixtures` feature |
| `tests/adversarial/test_adversarial_oracle.py`, `tools/reference_oracle/cross_verify.py` | the `reference_oracle` binary |
| `tests/integration/test_qr_real_node.py` | release host libraries and a local `anvil` (Foundry) on `PATH` |
| `tests/integration/test_qr_bitcoin_regtest.py` | release host libraries and a local `bitcoind` |

## Building what the tests load

From the repository root:

```sh
# host libraries as shipped: no test-only exports
cargo build --locked -p wallet_ffi -p vault_ffi

# the same libraries with the test-only exports, kept apart in target/test-fixtures
cargo build --locked -p wallet_ffi -p vault_ffi --features test-fixtures --target-dir target/test-fixtures

# reference oracle (a workspace member, so the binary lands in target/release)
cargo build --release --locked -p reference_oracle

# only for the two real-node suites
cargo build --release --locked -p wallet_ffi -p vault_ffi

python3 -m pip install -r tests/requirements.txt
python3 -m pytest tests -q
```

The `test-fixtures` feature adds exports such as `vault_load_test_mnemonic`, which load a public test mnemonic without the password flow. The shipped libraries must not contain them (`tools/release_checks/verify_qr_apks.py` checks the APKs for that), so the fixture build goes to its own directory and is never the library an app loads.

`tests/host_native.py` resolves every path: `wallet_ffi.dll` on Windows, `libwallet_ffi.dylib` on macOS, `libwallet_ffi.so` on Linux, and likewise for `vault_ffi` and the oracle binary.

## Environment variables

| Variable | Effect |
|---|---|
| `WALLET_FFI_PATH`, `VAULT_FFI_PATH` | host libraries as shipped. Default: `target/debug/` (the real-node suites default to `target/release/`) |
| `WALLET_FFI_TEST_FIXTURES_PATH`, `VAULT_FFI_TEST_FIXTURES_PATH` | fixture-build libraries. Default: `target/test-fixtures/debug/`, then `target/debug/` |
| `BITCOIND_PATH` | `bitcoind` for the regtest suite. Default: `target/test-tools/bitcoin-31.1/bin/bitcoind` |
| `FCW_ALLOW_MISSING_FFI_DLL=1` | `test_h2_*` skips instead of failing when its libraries are missing or lack the test exports |
| `FCW_ALLOW_MISSING_NODE_TOOLS=1` | the two real-node suites skip instead of failing when `anvil` or `bitcoind` is missing |
| `FCW_STRICT_HOST_CHECK=1` | also run `check_env.py --strict` against this machine's toolchain |

## What to expect

With both library builds and the oracle in place, and no `anvil`, `bitcoind` or Android SDK on the machine, a Linux run on 2026-12-14 gave `384 passed, 5 skipped, 6 xfailed, 3 errors`:

- **3 errors** are the real-node suites failing closed because `anvil` and `bitcoind` are absent. With `FCW_ALLOW_MISSING_NODE_TOOLS=1` they are skipped instead. Those suites were not run in that session.
- **5 skipped** are the opt-in strict toolchain check and the APK / Play bundle inspection tests, which need Android SDK and NDK tools.
- **6 xfailed** are older tests that ask the core for something the current release rejects on purpose: four `test_g6_*` tests request Bitcoin mainnet signing (only regtest is enabled) and two `test_g4_*` tests request Personal Sign and EIP-712 (not enabled in the QR transaction release). They are marked `xfail(strict=True)`, so they turn into failures if that behaviour changes.

Without the fixture build, the `test_g3_*`, `test_g4_*`, `test_g6_*` and `test_g7_*` suites skip with a message naming the library that lacks the test exports, and `test_h2_*` fails unless `FCW_ALLOW_MISSING_FFI_DLL=1` is set.

`tests/android/public_review_observer/` and `tools/nfc_probe/` are Android helpers for emulator and device runs; they are not part of `pytest tests`.
