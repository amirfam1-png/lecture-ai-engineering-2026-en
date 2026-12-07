# Day 7 homework runbook (Basic → Implementation → Advanced 1 → Advanced 2)

Everything runs in your Codespace on the `lec07` branch. Commands assume you start at the repo root unless a `cd` is shown.
Paste **real output** into `lectures/07/answer.md` at each `RECORD` marker. Always use the redacted plan command:

```bash
redact() { sed -E 's/[0-9]{12}/<ACCOUNT_ID>/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/<EMAIL>/g'; }
# usage: terraform show -no-color day7.tfplan | redact
```

## 0. Setup (once)

Already done on GitHub: branch `lec07` was created from the course tag `lec07-start` (your `main` had merge conflicts with the course updates in `app/agent.py`, `app/tools.py` and `.gitignore`, so it was left untouched). This kit and a prefilled `lectures/07/answer.md` are committed on `lec07`.

1. Open a Codespace on your fork, then:
   ```bash
   git fetch origin
   git switch lec07
   ```
2. Run **Codespaces: Rebuild Container** (Ctrl+Shift+P), then check: `terraform version && aws --version && node --version`
3. Exercise STEP 1 to STEP 6 from `problem.md` (SSO, state bucket, build, plan, apply, verify). Keep resources running.

```bash
export AWS_PROFILE=lecture-practical-ai-engineering
cd simplechat/terraform
FN=$(terraform output -raw chat_lambda_function_name)
LOGS() { aws logs tail "/aws/lambda/${FN}" --since 10m --filter-pattern '?"Using model" ?"Bedrock response" ?"Gemini response" ?REPORT ?Error ?Switching'; }
```

## 1. Basic

1. Ask in the browser: **"Explain Terraform state in two sentences."** (reuse this exact question at every level).
2. `LOGS` → RECORD time, `Using model:`, `usage.inputTokens` / `outputTokens`, `REPORT Duration`.
3. Unauthenticated call, RECORD first line (expect `HTTP/2 401`):
   ```bash
   curl -i -X POST "$(terraform output -raw chat_api_endpoint)" -H 'Content-Type: application/json' \
     -d '{"message":"hello","conversationHistory":[]}' | head -1
   ```
4. `terraform state list` → RECORD (the role mapping in answer.md is already written; check it matches).
5. Cost: plug your real per-call tokens in:
   ```bash
   python3 -c "IN=<input_tokens>; OUT=<output_tokens>; N=20000; print(round(N*(IN*0.06+OUT*0.24)/1e6,4),'USD/month')"
   ```
   Commit: `git add lectures/07 && git commit -m "Lecture 07 Basic" && git push -u origin lec07`

## 2. Implementation (Nova Lite → Nova Micro)

1. In `terraform.tfvars` change only: `model_id = "us.amazon.nova-micro-v1:0"`
2. ```bash
   terraform plan -out=day7.tfplan && terraform show -no-color day7.tfplan | redact | tail -40
   ```
   Expect `Plan: 0 to add, 1 to change, 0 to destroy.` (Lambda `MODEL_ID` in place). **Stop if anything is replaced.** RECORD.
3. `terraform apply day7.tfplan`, ask the same question, `LOGS` → RECORD answer quality, tokens, Duration vs Basic.
4. Rollback: set `model_id` back to `us.amazon.nova-lite-v1:0`, plan (expect 1 change), apply, check `Using model: us.amazon.nova-lite-v1:0`. RECORD.

## 3. Advanced 1 (Bedrock → Gemini)

1. Minimal request first (RECORD `usageMetadata`, never the key):
   ```bash
   curl -s "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent" \
     -H "x-goog-api-key: $GEMINI_API_KEY" -H "Content-Type: application/json" \
     -d '{"contents":[{"role":"user","parts":[{"text":"Explain Terraform state in two sentences."}]}]}' | jq '.usageMetadata, .candidates[0].finishReason'
   ```
2. Store key (outside Terraform, so not in state):
   ```bash
   aws secretsmanager create-secret --name simplechat/gemini-api-key --secret-string "$GEMINI_API_KEY" --query Name
   ```
3. Apply code: `cd ../.. && git apply lectures/07/kit/patches/advanced1-gemini.patch && cd simplechat/terraform`
   In `terraform.tfvars`: `model_id = "gemini-3.5-flash-lite"`
4. Plan, review (expect roughly `1 to add, 1 to change, 0 to destroy`: new `aws_iam_role_policy.chat_lambda_gemini_secret`, Lambda code hash + env `GEMINI_SECRET_ARN`). Apply.
5. Ask the same question. `LOGS` → RECORD `Using model:` and `Gemini response:` (tokens, finishReason).
   If it fails, the log line says why: `HTTP 404` model/URL, `401/403` key, `400` JSON, `429` quota, `AccessDenied ... GetSecretValue` IAM. RECORD the failure and fix.
6. Restore Bedrock:
   ```bash
   cd ../.. && git apply -R lectures/07/kit/patches/advanced1-gemini.patch && git status && cd simplechat/terraform
   ```
   `model_id = "us.amazon.nova-lite-v1:0"`. Plan: expect `0 to add, 1 to change, 1 to destroy` (the secret policy). Apply, check `Using model: us.amazon.nova-lite-v1:0`. RECORD. Keep the secret until final cleanup.

## 4. Advanced 2 (Blue/Green via `live` alias)

Baseline check: `git status` clean under `simplechat/`, Nova Lite, `terraform plan` → `No changes.`

**2-1 by hand**
1. `cd ../.. && git apply lectures/07/kit/patches/advanced2-bluegreen.patch && cd simplechat/terraform`
   Plan: expect `3 to add, 3 to change, 2 to destroy` (permission + deployment replaced). Apply. `terraform output chat_lambda_latest_version` (call it V1). Test chat (wait 1-2 min if 500).
2. Criteria are pre-written in answer.md (edit before Green if you disagree).
3. Green, in `terraform.tfvars` (replace model line, do not duplicate):
   ```hcl
   model_id       = "us.amazon.nova-micro-v1:0"
   stable_version = "<V1>"
   canary_weight  = 0.1
   ```
   Plan: expect `0 to add, 2 to change, 0 to destroy`. Apply.
4. Canary, 30 calls:
   ```bash
   for i in $(seq 1 30); do aws lambda invoke --function-name "${FN}:live" --cli-binary-format raw-in-base64-out \
     --payload '{"body":"{\"message\":\"Hello\",\"conversationHistory\":[]}"}' --query ExecutedVersion --output text /dev/null; done | sort | uniq -c
   LOGS
   ```
   Compare per version (log stream name contains `[V]`): errors, warm `REPORT Duration` (skip lines with `Init Duration`), `Using model`. Fewer than 3 Green samples → run again. RECORD + decision.
5. Switch: `stable_version = "<V2>"`, `canary_weight = 0` → plan (1 alias change, `routing_config` removed) → apply → rerun loop, expect all V2.
6. Rollback, timed:
   ```bash
   # set stable_version = "<V1>" first
   time (terraform plan -out=day7.tfplan && terraform apply day7.tfplan)
   ```
7. Drift: `aws lambda update-alias --function-name "$FN" --name live --function-version <V2> --query FunctionVersion` then `terraform plan` (Terraform wants to set it back to V1). Decide which is authoritative; to keep code authoritative, apply. RECORD.
8. Commit + push.

**2-2 with an AI agent (approval required at each step)**
Use the prompt in answer.md (Green = `maxTokens` 16 in `index.py`). Approve only after you read: plan counts, canary table, `stopReason`/answer text. Expected outcome: counts and latency look fine but answers are truncated (`stopReason: max_tokens`), so the correct decision is **rollback**. RECORD the three reports, your decisions, and anything the AI got wrong. Then revert `index.py`, set Blue back, apply.

## 5. Submit, then clean up

```bash
git add lectures/07 && git commit -m "Lecture 07 homework" && git push
```
Open PR `lec07 → main` in your fork. Make the fork public. Then cleanup (problem.md): `terraform destroy`, `./simplechat/scripts/delete-state-bucket.sh`, delete the Gemini secret, record results, push.
