#!/usr/bin/env bash
# Full Lecture 09 run inside a Codespace of this course repo (which already has GEMINI_API_KEY).
# Usage: LEC09_PASS=... bash lectures/09/eval/codespace_run.sh
# Steps: get index -> set up open-quri demo-api -> baseline run (22 q) -> one prompt change ->
# rerun (22 q) -> revert -> push the encrypted traces to branch tmp-lec09-results.
set -euo pipefail
: "${LEC09_PASS:?set LEC09_PASS}"
: "${GEMINI_API_KEY:?GEMINI_API_KEY secret is not available in this Codespace}"

REPO="$(git rev-parse --show-toplevel)"
EVAL="$REPO/lectures/09/eval"
W=/tmp/lec09run
mkdir -p "$W"
LOG="$W/progress.log"
exec > >(tee -a "$LOG") 2>&1
echo "== start $(date -Is)"

export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv self update -q 2>/dev/null || true
uv --version

cd "$W"
[ -d open-quri ] || git clone -q --depth 1 https://github.com/matsuolab/open-quri
OQ="$W/open-quri"
DA="$OQ/apps/demo-api"
mkdir -p "$DA/data"

if [ ! -f "$DA/data/index.sqlite" ]; then
  git -C "$REPO" fetch -q origin tmp-lec09-blob
  git -C "$REPO" show FETCH_HEAD:index.sqlite.enc > "$W/index.enc"
  openssl enc -d -aes-256-cbc -pbkdf2 -pass env:LEC09_PASS -in "$W/index.enc" -out "$DA/data/index.sqlite"
  rm -f "$W/index.enc"
fi
ls -la "$DA/data/index.sqlite"

printf 'LLM_PROVIDER=gemini\nANSWER_AGENT_MODEL_NAME=gemini-3.5-flash-lite\nQURI_TRACE=1\nQURI_TRACE_FILE=data/traces.jsonl\n' > "$DA/.env"
(cd "$OQ" && uv sync -q --frozen --package quri-demo-api)

start_api() {
  (cd "$DA" && INDEX_DB_PATH="$DA/data/index.sqlite" nohup uv run uvicorn src.main:create_app --factory \
     --host 127.0.0.1 --port 8001 > "$W/api_$1.log" 2>&1 & echo $! > "$W/api.pid")
  for i in $(seq 1 90); do
    curl -fs http://127.0.0.1:8001/health >/dev/null 2>&1 && { echo "api up ($1)"; return 0; }
    sleep 2
  done
  echo "api failed to start"; tail -50 "$W/api_$1.log"; exit 1
}
stop_api() { kill "$(cat "$W/api.pid")" 2>/dev/null || true; pkill -f "uvicorn src.main:create_app" || true; sleep 3; }

run_all() {
  local tag=$1
  : > "$DA/data/traces.jsonl"
  python3 "$EVAL/run_questions.py" --wait 30 --log "$W/run_log_$tag.jsonl"
  # resend errors up to 2 more times
  for attempt in 1 2; do
    missing=$(python3 - "$DA/data/traces.jsonl" "$EVAL/questions.jsonl" <<'PY'
import json,sys
done={" ".join(json.loads(l)["question"].split()) for l in open(sys.argv[1]) if l.strip()}
qs=[json.loads(l) for l in open(sys.argv[2]) if l.strip()]
print(" ".join(q["id"] for q in qs if " ".join(q["question"].split()) not in done))
PY
)
    [ -z "$missing" ] && break
    echo "resending: $missing"; sleep 60
    python3 "$EVAL/run_questions.py" --wait 30 --only $missing --log "$W/run_log_$tag.jsonl"
  done
  cp "$DA/data/traces.jsonl" "$W/traces_$tag.jsonl"
  echo "$tag traces: $(wc -l < "$W/traces_$tag.jsonl")"
}

stop_api; start_api before
run_all before
stop_api

python3 "$EVAL/apply_change.py" "$OQ"
start_api after
run_all after
stop_api
python3 "$EVAL/apply_change.py" "$OQ" --revert

# Ship results back encrypted (traces hold course-material excerpts; the repo is public)
cd "$W"
tar czf results.tgz traces_before.jsonl traces_after.jsonl run_log_before.jsonl run_log_after.jsonl api_before.log api_after.log progress.log
openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:LEC09_PASS -in results.tgz -out results.enc
cd "$REPO"
blob=$(git hash-object -w "$W/results.enc")
tree=$(printf '100644 blob %s\tresults.enc\n' "$blob" | git mktree)
commit=$(git -c user.name=lec09 -c user.email=lec09@users.noreply.github.com commit-tree "$tree" -m "lec09 results (encrypted, temporary)")
git push -q -f origin "$commit:refs/heads/tmp-lec09-results"
echo "== done $(date -Is)  RESULTS PUSHED"
