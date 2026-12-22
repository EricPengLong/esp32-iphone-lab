#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
cargo test --locked --release --manifest-path work/arena/Cargo.toml --bin jump
/usr/bin/python3 -B work/local/test_landing.py
/usr/bin/python3 -B work/local/check.py
