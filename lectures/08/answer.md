# Lecture 08 answers

## Exercise

<!-- Leave incomplete steps blank. -->

- STEP 1–3 decisions (pass / fail):
- Why STEP 2 failed, based on the runs and traces:
- Notes or questions:

## Homework

<!-- Complete one level. -->

- Level (Basic / Implementation / Advanced): Implementation
- What you did:
  - Added the rule `cited_pages_retrieved` to `check_answer` in `app/gate.py` (display name "Cited pages" in `CHECK_NAMES`). It passes only if every (lecture, page) cited in the answer is in `retrieved`, the pairs returned by `search_materials`.
  - New helper `cited_pages()` extracts all cited pages, not just the first one: lists (`p.51, p.52`, `p.51, 52 and p.53`) and short ranges (`p.10–12`). It reuses `CITATION` for the first page and a second regex, `MORE_PAGES`, for what follows. A bare number counts only after a comma or "and", so text like "In 2024, 30 teams" after a citation is not read as a page.
  - For a translated PDF, `retrieved` already stores the displayed page of the primary citation, and the rule compares against that, so `Lecture 2 · Japanese source p. 52 · translated PDF p.75` is checked as p.52.
  - An answer with no citation passes this rule on purpose; the existing "Citation" rule already fails it, so one defect is not counted twice.
  - Added 4 unit tests to `tests/test_gate.py` (p.52 vs p.99, page lists and ranges, unrelated numbers, primary citation page).
- Results:
  - Step 4 checks: `Lecture 2 · translated PDF, p. 52` -> `cited_pages_retrieved: True`; `... p. 99` -> `False`. Same with `Lecture 2 · PDF p.52 / p.99`.
  - `pytest`: 34 passed (30 existing + 4 new). `python -m app.gate --stage 0`: passed, "Changed since baseline: none".
  - Full gate `--name new-rule` (gemini-3.5-flash-lite, commit 014395a): Stage 0 34 passed; Stage 1 all 3 regression cases passed every rule, including Cited pages (lec01-5steps, lec02-lora, lec03-loop). pass_rate 1.00, citation_rate 1.00, search_error_rate 0.00, requests_per_question 2.33 (same as the Japanese baseline), latency mean 4.3 s / median 3.7 s / max 6.8 s. Decision: all regression cases passed. Saved in MLflow as run `new-rule`.
  - Environment issue found on the way: my Codespace used the default image's Python 3.14, whose sqlite3 has no `enable_load_extension`, so `test_built_index_can_be_searched` failed and Stage 0 stopped the gate. Rebuilding `.venv` with uv-managed Python 3.12 (`UV_PYTHON_PREFERENCE=only-managed uv sync --frozen --python 3.12`) fixed it. The gate caught a runtime environment difference, not a code change, which is a good argument for pinning the Python version too.
- Notes or questions:
  - The rule catches invented page numbers with zero extra LLM calls, so it fits in Stage 1 without using the request budget.
  - It checks that a cited page was retrieved, not that the page supports the claim. A wrong but retrieved page still passes; that needs LLM grading (Stage 2).
  - Adding a rule changes the evaluation method, so pass rates before and after this commit should not be compared directly (Part 2/4). The gate version should be recorded in the run.
