# Lecture 07 answers

<!-- Every <PASTE ...> must be replaced with real, redacted output before submitting. Delete any section you did not complete. -->

## Exercise

- STEP 3 final plan line: `Plan: 36 to add, 0 to change, 0 to destroy.`
- STEP 3 block `# aws_lambda_function.chat will be created` (redacted):

```text
  # aws_lambda_function.chat will be created
  + resource "aws_lambda_function" "chat" {
      + architectures                  = (known after apply)
      + arn                            = (known after apply)
      + code_sha256                    = (known after apply)
      + filename                       = "./.build/chat_lambda.zip"
      + function_name                  = "simplechat-chat"
      + handler                        = "index.lambda_handler"
      + id                             = (known after apply)
      + invoke_arn                     = (known after apply)
      + last_modified                  = (known after apply)
      + memory_size                    = 128
      + package_type                   = "Zip"
      + publish                        = false
      + qualified_arn                  = (known after apply)
      + qualified_invoke_arn           = (known after apply)
      + region                         = "us-east-1"
      + reserved_concurrent_executions = -1
      + response_streaming_invoke_arn  = (known after apply)
      + role                           = (known after apply)
      + runtime                        = "python3.14"
      + signing_job_arn                = (known after apply)
      + signing_profile_version_arn    = (known after apply)
      + skip_destroy                   = false
      + source_code_hash               = "97za2F2JQ5p2DkQFhVZZKgsRebHPG5rElraaqnXIPoM="
      + source_code_size               = (known after apply)
      + tags_all                       = {
          + "Environment" = "Dev"
          + "ManagedBy"   = "Terraform"
          + "Project"     = "simplechat"
        }
      + timeout                        = 30
      + version                        = (known after apply)

      + environment {
          + variables = {
              + "MODEL_ID"                = "us.amazon.nova-lite-v1:0"
              + "SHARED_BEDROCK_ROLE_ARN" = "arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock"
            }
        }

      + ephemeral_storage (known after apply)

      + logging_config (known after apply)

      + tracing_config (known after apply)
    }
```

  Checked before apply: function `simplechat-chat`, runtime `python3.14`, `MODEL_ID = us.amazon.nova-lite-v1:0`, `SHARED_BEDROCK_ROLE_ARN` set, timeout 30 s. No deletions or replacements. `aws_iam_role_policy.chat_lambda_bedrock` allows only `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream` (Resource `*`) and `sts:AssumeRole` on the shared role.

- STEP 4 final apply line: `Apply complete! Resources: 36 added, 0 changed, 0 destroyed.`
- STEP 4 `cloudfront_distribution_id`: `E3PW2V26TMCHFP`
- STEP 5 unauthenticated API result (first curl line): `HTTP/2 401`
- STEP 5 Lambda logs (filtered, redacted):

```text
2026-12-07T01:06:47.020000+00:00 2026/12/07/[$LATEST]87a9dab7e0af4047ac219f1cbd80d59d Using model: us.amazon.nova-lite-v1:0
2026-12-07T01:06:49.386000+00:00 2026/12/07/[$LATEST]87a9dab7e0af4047ac219f1cbd80d59d Switching to the shared Bedrock role (temporary, for lecture 7): arn:aws:iam::<ACCOUNT_ID>:role/simplechat-shared-bedrock
2026-12-07T01:06:50.876000+00:00 2026/12/07/[$LATEST]87a9dab7e0af4047ac219f1cbd80d59d Bedrock response: {"output": {"message": {"content": [{"text": "Terraform state is a record of the resources managed by Terraform, including their current configuration and metadata. It allows Terraform to map real-world resources to its internal code, ensuring accurate and consistent deployments."}], "role": "assistant"}}, "stopReason": "end_turn", "usage": {"inputTokens": 7, "outputTokens": 40, "totalTokens": 47, "cacheReadInputTokenCount": 0, "cacheWriteInputTokenCount": 0}}
2026-12-07T01:06:50.880000+00:00 2026/12/07/[$LATEST]87a9dab7e0af4047ac219f1cbd80d59d REPORT RequestId: b9b7c322-7cd5-4623-8310-dabfc658e8c3	Duration: 5687.26 ms	Billed Duration: 6039 ms	Memory Size: 128 MB	Max Memory Used: 92 MB	Init Duration: 351.53 ms
```

- Observations and questions: My own account's Bedrock returned `ThrottlingException` (zero daily token allowance), so Lambda switched to the shared role after one retry. That fallback added about 2.4 s (01:06:47 → 01:06:49) to this first call, so the 5.7 s Duration is not representative of normal latency. The 401 comes from the API Gateway Cognito authorizer, so an unauthenticated request never invokes Lambda and never reaches Bedrock. Cost exposure from anonymous traffic is limited to API Gateway and CloudFront.

## Homework

- Progress: Basic ✅ / Implementation ✅ / Advanced 1 ⏳ / Advanced 2 ⏳
- Work performed: Deployed simplechat with Terraform (saved plan reviewed, then applied), verified Cognito sign-in and a chat answer in the browser, confirmed 401 for unauthenticated API calls, read Lambda logs, mapped resources to roles and estimated monthly inference cost. Planned code changes for later levels are kept as patches in `lectures/07/kit/patches/`; redacted evidence is in `lectures/07/evidence/`.

### Basic

**Operation (same question at every level: "Explain Terraform state in two sentences.")**

| Item | Value |
|---|---|
| Time (UTC) | 2026-12-07T01:06:47Z |
| Model (`Using model:`) | `us.amazon.nova-lite-v1:0` (via the shared Bedrock role) |
| Input / output tokens (`usage`) | 7 / 40 (`stopReason: end_turn`) |
| Execution time (`REPORT Duration`) | 5687.26 ms, billed 6039 ms, 92/128 MB used. Cold start: yes, `Init Duration` 351.53 ms. Includes the ~2.4 s fallback to the shared role |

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

- Per call: 7 × 0.06/1M + 40 × 0.24/1M = $0.00001002
- Monthly inference: 20,000 × $0.00001002 = **≈ $0.20 per month**
- This is a single-turn lower bound. History is resent on every turn (up to 20 messages), so turn *n* costs roughly *n* × the single-turn input. A 5-turn conversation multiplies input tokens by about 3 on average.
- Other charges before free tier: Lambda (requests + 128 MB × duration), API Gateway REST (per million requests), CloudFront (requests + transfer), S3 (small), CloudWatch Logs (ingestion; the handler logs full payloads, so log volume is worth watching). Compare these against the inference figure once you have real numbers.

- Where I used AI and what I verified myself: Claude (AI) prepared the runbook and patches and operated the Codespace terminal at my request. I signed in to GitHub, approved the AWS device code, signed in to the app and checked the answer myself. Every plan was reviewed (counts, deletions, replacements, IAM) before apply, and all numbers here come from this deployment's plan, logs and state.
- Observations and questions: At this usage inference is very cheap (about $0.20/month for 20,000 single-turn calls), so the per-request services and log ingestion matter relatively more. The handler logs the full request payload and model response; for production I would log only metadata and token counts to cut log cost and avoid storing user text.

### Implementation

- Change and reason: `model_id` Nova Lite → `us.amazon.nova-micro-v1:0` (tfvars only). Reason: test whether a cheaper text-only model is good enough for short chat answers.
- Plan differences: `Plan: 0 to add, 1 to change, 0 to destroy.` Changed: `aws_lambda_function.chat` in place, `environment.MODEL_ID` only. No replacement.
- Before/after for the same question:

| | Nova Lite | Nova Micro |
|---|---|---|
| Answer (2nd call) | "Terraform state is a record of the resources provisioned by Terraform, tracking the mapping between Terraform configurations and deployed infrastructure. It allows Terraform to understand changes over time…" | "Terraform state is a file or database that keeps track of the resources managed by Terraform, recording their actual state to enable accurate planning and applying of configuration changes…" |
| Quality | Correct, two sentences, mentions config-to-resource mapping | Correct, two sentences, slightly more generic; no visible quality loss for this question |
| Input / output tokens | 7 / 40-43 (`end_turn`) | 7 / 47-52 (`end_turn`) |
| Warm Duration (ms) | 762.97 | 568.59 |
| Cold Duration (ms, incl. shared-role fallback) | 5188.01 (Init 335.16) | 4279.93 (Init 300.79) |

- Rollback procedure and result: restored `model_id = "us.amazon.nova-lite-v1:0"` in `terraform.tfvars` (no tracked files were changed, `git status` clean under `simplechat/`). Plan `0 to add, 1 to change, 0 to destroy`, apply `0 added, 1 changed, 0 destroyed`; logs show `Using model: us.amazon.nova-lite-v1:0` at 01:09:54Z.
- Method: same question sent with `aws lambda invoke` twice per model (first call cold, second warm), so both models ran under identical conditions. One sample each is too few to claim a latency difference; Micro's answers were slightly longer (more output tokens) but each token is cheaper.
- Evidence: `lectures/07/evidence/impl_plan_excerpt.txt`, `impl_apply_and_rollback.txt`, `impl_lambda_logs.txt`, `impl_answer_*.txt`.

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
