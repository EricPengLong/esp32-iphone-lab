#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
cargo build --release --locked --manifest-path work/arena/Cargo.toml --bin jump
mkdir -p bin
cp work/arena/target/release/jump bin/
swiftc -O work/local/main.swift work/local/Match.swift -o work/local/reader
