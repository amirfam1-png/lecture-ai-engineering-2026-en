# Lecture 09 homework run (Implementation level)

Note: the submitted results were produced with the same scripts on a GitHub Actions runner (private repo, because the index is student-only), since the Codespaces quota was used up. `apply_change_retrieval.py` is the homework change; `apply_change.py` is the exercise STEP 3 change.

Set-up: open-quri in Codespaces with Gemini, the same as problem.md Setup B. The plan sends 22 questions with the original prompt, makes one system-prompt change (the STEP 3 sentence), then sends all 22 again. Implementation needs only 2 cases (one failure and one ○ control), but rerunning all 22 also checks for regressions.

Time: about 12 minutes per run at 30 s per question (Gemini free tier, about 2 per minute).

## 1. Codespace (once)

1. Fork https://github.com/matsuolab/open-quri.
2. GitHub Settings > Codespaces > Secrets: edit `GEMINI_API_KEY` and add the open-quri fork under Repository access.
3. On the fork: Code > Codespaces > Create codespace on main. Wait for the prompt.
4. Create `apps/demo-api/.env` with:

```text
LLM_PROVIDER=gemini
ANSWER_AGENT_MODEL_NAME=gemini-3.5-flash-lite
```

5. Download `aie-index-gemini.zip` from the course Google Drive folder, drag it into `apps/demo-api/`, then:

```bash
cd apps/demo-api && unzip aie-index-gemini.zip && cd ../..
```

## 2. Get the scripts

```bash
mkdir -p lec09 && cd lec09
for f in questions.jsonl run_questions.py summarize.py apply_change.py; do
  curl -fsSLO https://raw.githubusercontent.com/amirfam1-png/lecture-ai-engineering-2026-en/lec09/lectures/09/eval/$f
done
cd ..
```

## 3. Baseline run (original prompt)

Terminal 1:

```bash
pnpm dev
```

Terminal 2 (wait until demo-api is up on 8001):

```bash
python3 lec09/run_questions.py --wait 30
```

If it prints "Resend these", run the command it prints. Then save the baseline traces and empty the file:

```bash
cp apps/demo-api/data/traces.jsonl lec09/traces_before.jsonl
: > apps/demo-api/data/traces.jsonl
```

## 4. One change, rerun

```bash
python3 lec09/apply_change.py .
sleep 10   # demo-api restarts on save
python3 lec09/run_questions.py --wait 30
cp apps/demo-api/data/traces.jsonl lec09/traces_after.jsonl
python3 lec09/apply_change.py . --revert
```

Check in terminal 1 that `prompt=` in `[versions]` changed between the runs.

## 5. Send back

In the Codespace Explorer, right-click `lec09/traces_before.jsonl` and `lec09/traces_after.jsonl` > Download, and attach both to the chat. Then stop the Codespace (Codespaces > Stop Current Codespace).

The traces hold only your questions, the model's answers and short material excerpts. They contain no API key.
