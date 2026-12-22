#!/usr/bin/env bash
# Les deux cibles sont fixées à 127.0.0.1 par le plan de phase 5.
set -euo pipefail
root="$(git rev-parse --show-toplevel)"
cd "$root"
mkdir -p artifacts
out="$(mktemp -d "$root/artifacts/k6-XXXXXXXX")"
mkdir -p "$out/artifacts/phase5"
echo "$out"
git rev-parse HEAD > "$out/sha.txt"
export ONMT_OLLAMA_URL=http://127.0.0.1:11434 ONMT_INDEX_DIR="$out/index"
export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1
unset ONMT_OLLAMA_TOKEN OLLAMA_API_KEY
[[ "${ONMT_DEMO_REQUIRED:-0}" == 0 ]]
run_profile() (
    mode=$1
    port=$2
    python -m uvicorn "$3" --host 127.0.0.1 --port "$port" --no-access-log >"$out/$mode-api.log" 2>&1 &
    pid=$!
    trap 'kill "$pid" 2>/dev/null || true; wait "$pid" || true' EXIT
    for attempt in {1..30}; do
        kill -0 "$pid"
        if curl --noproxy '*' -fs --max-time 2 "http://127.0.0.1:$port/health" >/dev/null; then
            break
        fi
        [[ "$attempt" != 30 ]] || exit 1
        sleep 1
    done
    kill -0 "$pid"
    cd "$out"
    MODE="$mode" K6_NO_USAGE_REPORT=true k6 run --quiet "$root/load_tests/k6.js" 2>&1 | tee "$mode.txt"
    test -s "artifacts/phase5/k6-$mode.json"
    curl --noproxy '*' -fsS --max-time 5 "http://127.0.0.1:$port/metrics" > "$mode.prom"
)
run_profile simule 8015 load_tests.simulateur:app
python -m app.rag indexer
run_profile reel 8016 app.main:app
