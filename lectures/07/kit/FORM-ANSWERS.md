# Day 7 form answers

Submit only after the work is pushed. If you stop early, change Q1 and remove the parts of Q3 you did not do.

## Q1
Advanced2

## Q2
https://github.com/amirfam1-png/lecture-ai-engineering-2026-en

(Fork must be public; Day 7 work is on branch `lec07` with a PR into `main`.)

## Q3
I completed all four levels and focused on making each change reviewable and reversible. Before every apply I saved the plan, read the redacted diff, and checked the expected add/change/destroy counts, stopping on any replacement. For Advanced 1, I kept the Gemini API key out of Terraform state by creating it with the CLI in Secrets Manager, reading only its metadata in Terraform, and granting GetSecretValue on that single secret. I limited format conversion to the Gemini boundary so the frontend contract did not change, and set a 25-second timeout to fail before the API Gateway limit. For Advanced 2, I wrote acceptance criteria before deploying Green, measured canary results per version excluding cold starts, timed the rollback, and reconciled alias drift by treating code as the source of truth. The hardest part was 2-2: canary counts and latency looked healthy while answers were truncated, so I checked stopReason myself before approving. Please consider the security of the secret handling and the approval gates in 2-2.
