# Lecture 07 answers

<!-- Every <PASTE ...> must be replaced with real, redacted output before submitting. Delete any section you did not complete. -->

## Exercise

- STEP 3 final plan line: <PASTE e.g. Plan: 36 to add, 0 to change, 0 to destroy.>
- STEP 3 block `# aws_lambda_function.chat will be created` (redacted):

```text
<PASTE>
```

- STEP 4 final apply line: <PASTE>
- STEP 4 `cloudfront_distribution_id`: <PASTE>
- STEP 5 unauthenticated API result (first curl line): <PASTE expected HTTP/2 401>
- STEP 5 Lambda logs (filtered):

```text
<PASTE>
```

- Observations and questions: The 401 comes from the API Gateway Cognito authorizer, so an unauthenticated request never invokes Lambda and never reaches Bedrock. Cost exposure from anonymous traffic is limited to API Gateway and CloudFront.

## Homework

- Progress: Basic ✅ / Implementation ✅ / Advanced 1 ✅ / Advanced 2 (2-1 ✅, 2-2 ✅) <EDIT to match what you finished>
- Work performed: Deployed simplechat with Terraform (saved plan → apply), verified auth and logs, estimated monthly inference cost; switched Nova Lite → Nova Micro and rolled back; replaced Bedrock with the Gemini API using a Secrets Manager key scoped by IAM; added a Lambda `live` alias for Blue/Green canary, switch, rollback and drift handling, first by hand and then with an AI agent under explicit approval gates. Code changes are versioned as patches in `lectures/07/kit/patches/`.

### Basic

**Operation (same question at every level: "Explain Terraform state in two sentences.")**

| Item | Value |
|---|---|
| Time (UTC) | <PASTE> |
| Model (`Using model:`) | <PASTE> |
| Input / output tokens (`usage`) | <PASTE> / <PASTE> |
| Execution time (`REPORT Duration`) | <PASTE> ms (cold start? <yes/no, Init Duration>) |

**Access**

| Who | Can do | Mechanism |
|---|---|---|
| Anyone on the internet | Load the static page (HTML/JS) over HTTPS | CloudFront serves the S3 bucket via Origin Access Control; the bucket itself blocks public access |
| Anyone on the internet | Call the API without a token → `401`, Lambda not invoked | API Gateway `COGNITO_USER_POOLS` authorizer on `POST /chat` |
| Nobody | Self sign-up | Cognito `allow_admin_create_user_only = true`; users exist only for `allowed_emails` |
| Users in `allowed_emails` | Sign in and chat | Cognito ID token sent as `Authorization` header |
| Lambda only | Call Bedrock / read logs | IAM role with `bedrock:InvokeModel*` and basic execution policy |

Login is required for every chat request; only static assets are public.

**Architecture → `terraform state list`**

| Role | Resources |
|---|---|
| CDN | `aws_cloudfront_distribution.website`, `aws_cloudfront_origin_access_control.website` |
| Static files | `aws_s3_bucket.website`, `aws_s3_bucket_policy.website`, `aws_s3_bucket_public_access_block.website`, `aws_s3_bucket_cors_configuration.website`, `aws_s3_object.frontend[...]`, `aws_s3_object.index_html`, `aws_s3_object.config_js` |
| Sign-in | `aws_cognito_user_pool.chatbot`, `aws_cognito_user_pool_client.chatbot`, `aws_cognito_user.allowed[0]` |
| API entry | `aws_api_gateway_rest_api.chatbot`, `aws_api_gateway_resource.chat`, `aws_api_gateway_authorizer.cognito`, `aws_api_gateway_method.chat_post`, `aws_api_gateway_integration.chat_post`, `aws_api_gateway_method.options[...]` and CORS responses, `aws_api_gateway_deployment.chatbot`, `aws_api_gateway_stage.prod` |
| Request handling | `aws_lambda_function.chat`, `aws_lambda_permission.api_gateway`, `aws_iam_role.chat_lambda`, `aws_iam_role_policy_attachment.chat_lambda_basic` |
| Answers (Bedrock) | `aws_iam_role_policy.chat_lambda_bedrock` (model is the `MODEL_ID` env var, not a resource) |
| Logs | `aws_cloudwatch_log_group.chat_lambda` (7-day retention) |

**Monthly estimate (100 users × 10 questions × 20 days = 20,000 calls)**

Nova Lite, US cross-region, Standard on-demand: input $0.06 / output $0.24 per 1M tokens (lecture slide 95, AWS Bedrock pricing accessed 2026-11-25).

- Per call: <IN> × 0.06/1M + <OUT> × 0.24/1M = $<PASTE>
- Monthly inference: 20,000 × per-call = **$<PASTE>**
- This is a single-turn lower bound. History is resent on every turn (up to 20 messages), so turn *n* costs roughly *n* × the single-turn input. A 5-turn conversation multiplies input tokens by about 3 on average.
- Other charges before free tier: Lambda (requests + 128 MB × duration), API Gateway REST (per million requests), CloudFront (requests + transfer), S3 (small), CloudWatch Logs (ingestion; the handler logs full payloads, so log volume is worth watching). Compare these against the inference figure once you have real numbers.

- Where I used AI and what I verified myself: AI (Claude) drafted the Advanced 1 and Advanced 2 code changes and this template. I ran every command, read every plan before apply, and all numbers above come from my own logs and plans.
- Observations and questions: <EDIT>

### Implementation

- Change and reason: `model_id` Nova Lite → `us.amazon.nova-micro-v1:0` (tfvars only). Reason: test whether a cheaper text-only model is good enough for short chat answers.
- Plan differences: <PASTE final line, expected `Plan: 0 to add, 1 to change, 0 to destroy.`> Changed: `aws_lambda_function.chat` in place, `environment.MODEL_ID` only. No replacement.
- Before/after for the same question:

| | Nova Lite | Nova Micro |
|---|---|---|
| Answer quality | <PASTE> | <PASTE> |
| Input / output tokens | <PASTE> | <PASTE> |
| Warm Duration (ms) | <PASTE> | <PASTE> |

- Rollback procedure and result: restored `model_id = "us.amazon.nova-lite-v1:0"`, plan <PASTE 1 change>, apply, `Using model: us.amazon.nova-lite-v1:0` confirmed in logs.

### Advanced 1

- Provider and model: Google Gemini API, `gemini-3.5-flash-lite` (`generateContent`, v1beta).
- API details:

| | Bedrock (before) | Gemini (after) |
|---|---|---|
| Auth | IAM role of Lambda (SigV4, no secret) | `x-goog-api-key` header |
| Request | `messages[{role, content:[{text}]}]`, `inferenceConfig.maxTokens` | `contents[{role: user\|model, parts:[{text}]}]`, `generationConfig.maxOutputTokens` |
| Response | `output.message.content[0].text`, `usage` | `candidates[0].content.parts[].text`, `usageMetadata`, `finishReason` |

  Conversion happens only at the Gemini boundary (`assistant` → `model`); the frontend contract (`conversationHistory` with `assistant`) is unchanged. Implemented with `urllib.request` (no extra package), 25 s timeout so Lambda fails before API Gateway's 29 s limit, HTTP errors logged with status code.
- How the key was provided: `aws secretsmanager create-secret` from the CLI (not Terraform, so the key never enters state). Terraform reads only `data.aws_secretsmanager_secret` metadata, grants `secretsmanager:GetSecretValue` on that one ARN, and passes the ARN as `GEMINI_SECRET_ARN`. Lambda fetches the key once per warm instance and caches it.
- Observed failure and evidence: <PASTE real failure if any, e.g. log line `Gemini HTTP error: 404 ...` and what fixed it. If none, write "None observed".>
- Results (Lambda logs):

```text
<PASTE Using model: gemini-3.5-flash-lite / Gemini response: {...usageMetadata...} / REPORT ...>
```

- Restoration before Advanced 2: <PASTE final plan line, expected `0 to add, 1 to change, 1 to destroy`> and `Using model: us.amazon.nova-lite-v1:0`.

### Advanced 2

- 2-1 criteria set before Green: (1) zero errors in Green invocations, (2) Green warm p50 Duration ≤ 2 × Blue warm p50, (3) answers relevant and complete (no truncation). Fewer than 3 Green samples → run another 30 calls before deciding; still fewer than 3 → no switch.
- 2-1 Green change: `model_id` Nova Lite → Nova Micro.
- 2-1 final plan lines: alias <PASTE expected 3 add, 3 change, 2 destroy> / canary <PASTE expected 0 add, 2 change, 0 destroy> / switch <PASTE> / rollback <PASTE>
- 2-1 canary counts by version and observed differences:

```text
<PASTE uniq -c output>
```

  <PASTE comparison: errors, warm Duration, Using model per version>
- 2-1 decision and reason: <PASTE>
- 2-1 rollback time: <PASTE real/user from `time`>
- 2-1 drift: after `update-alias` to V2 outside Terraform, `terraform plan` showed <PASTE>. I treated the Terraform code as authoritative and <applied to restore / updated tfvars to match>, because an untracked manual change would be silently overwritten by the next apply.
- 2-2 AI used and prompt: <AI name, e.g. Claude Code with manual approval>

```text
Help me deploy the simplechat Lambda with Blue/Green routing through the live alias. Work in simplechat/terraform and follow section 2-1 of lectures/07/problem.md.

Green change: set maxTokens to 16 in simplechat/lambda/index.py so an answer is truncated.
Acceptance criteria: zero errors, warm latency at most twice Blue, no truncation (stopReason is not max_tokens), answer text is complete.

Stop and report before applying Green, after measuring the canary, and before applying a switch or rollback. Wait for my explicit approval each time. Report the plan, then a table of version counts, errors, latencies and stopReason with a justified recommendation. Apply only the plan file I approved. Keep -auto-approve off. Avoid terraform destroy, state commands, force-unlock and AWS settings changes. Edit only terraform.tfvars and the files needed for Green. Leave account IDs, emails and tokens out of reports. Stop and ask if anything differs from expectations.
```

- 2-2 deployment report and decision: <PASTE>
- 2-2 canary report and decision: <PASTE; check stopReason and answer text yourself>
- 2-2 switch report and decision: <PASTE>
- 2-2 AI mistakes or rule violations and differences from 2-1: <PASTE>

## Cleanup

- Cleanup status: <done / scheduled YYYY-MM-DD>
- Final `terraform destroy` line: <PASTE>
- Final state bucket deletion line (redacted): <PASTE>
- Gemini secret deleted: <PASTE>
