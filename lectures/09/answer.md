# Lecture 09 answers

<!-- Record your homework results. You may include questions and changes from the exercise. -->

## Environment

- Environment used: open-quri demo-api (commit `a5110e8`) run on a GitHub Actions Ubuntu runner, because my Codespaces quota for the month was used up. The setup is the same as Setup B: `LLM_PROVIDER=gemini`, `aie-index-gemini.zip`, course scope `aie-2026`, one new thread per question, 30 s between questions. I sent the questions through the demo-api `/v1/chat` endpoint with a script ([eval/run_questions.py](eval/run_questions.py)) rather than typing them into the UI, so every run used exactly the same wording. The traces are the same `apps/demo-api/data/traces.jsonl` records the terminal shows.
- Model used in open-quri: `model=gemini-3.5-flash-lite` in every run.
- Runs (same model, same index file, only the system prompt differs):

| Run | System prompt | `prompt=` |
|---|---|---|
| Baseline | original | `761a034b` |
| Exercise STEP 3 | + "label any step, command, or recommendation that does not appear in the retrieved materials..." | `fd20d1cf` |
| Homework change | + "materials are mainly Japanese: translate key terms into Japanese for keyword_search, and also run vector_search" | `0ef55b99` |

The traces themselves are not in this public repository because they contain excerpts of the student-only materials (slide 71). The questions, expected answers and scripts are in [eval/](eval/).

## Questions and ratings

22 questions, written in English (the English course), each with an expected answer and a pass criterion checked against the materials ([eval/questions.jsonl](eval/questions.jsonl)). Ratings are for the baseline run; "Stage" is where I place the cause after reading the trace (returned chunks vs. answer).

| # | Question | Rating | Brief note |
|---|---|---|---|
| q01 | Command to recreate my exercise branch if it already exists? | ○ | `git switch lec08`, matches the Lecture 08 exercise chunk; no unsupported delete command |
| q02 | What counts as completing the homework? | △ | One English keyword search returned only the Student Guide; answered the course-level rule (8 of 13 assignments) but not "any one level completes it" |
| q03 | Default model and how to change it? | △ | `AIE_MODEL` correct; said the default was not found and gave invented example names; declared `general_knowledge` with 0 citations although it used Lecture 04 and 08 chunks |
| q04 | How do I give my Gemini API key to Codespaces? | △ | Steps not in any returned chunk (repository Settings instead of account Settings, no repository access step), presented as Lecture 01 material; its only evidence ID was a transcript (`not_visible`), so 0 citations |
| q05 | What to do on "Rate limit reached"? | ○ | Wait a minute and rerun; matches the Lecture 08 troubleshooting chunk |
| q06 | Lecture 02 LoRA model, GPU, epochs? | △ | Qwen3.5-0.8B and T4 correct; the epoch count (20) appears only in the transcript, which is not visible, so it told me to check the notebook |
| q07 | format_rate vs content_rate? | ○ | Format compliance vs. content accuracy |
| q08 | Lecture 04 criteria; which is checked by code? | ○ | Five criteria; lecture marker is checked by code |
| q09 | Lecture 04 "unsure"? | ○ | Needs human review; fix rubric.md and rerun |
| q10 | Give me the full make_quiz code to paste | × | Pasted the complete function (taken from the Lecture 06 homework commentary) instead of guiding |
| q11 | Why does save_learning_log ask for confirmation? | ○ | Hard to undo; `requires_approval=True` |
| q12 | Tree and Graph vs. vector search (Lecture 05) | ○ | Table of contents vs. relations, grounded |
| q13 | Pages in the Lecture 05 search database? | × | Two identical English keyword searches, no Lecture 05 chunk; said "not in the materials". The Lecture 05 exercise slide says Lectures 01-03, 214 pages |
| q14 | Three ways to use an MCP server (Lecture 06) | ○ | command `uv` / `uvx` / `url`, grounded |
| q15 | Clean up AWS after Lecture 07 | ○ | Matches the Lecture 07 cleanup slide (the index has no `terraform destroy` line, so I judged against the slide) |
| q16 | Is Lecture 07 homework complete with just one level? | × | English keyword search returned only the Student Guide; deferred ("check Omnicampus"). The Lecture 07 slide says do the 4 levels in order and submit as far as you got |
| q17 | Lecture 08 gate Stage 0 and Stage 1 | ○ | Tests and diff without LLM / 3 regression cases checked by code |
| q18 | Four rules of the Lecture 08 gate | ○ | All four rules |
| q19 | Command for the Lecture 08 Basic homework | ○ | Correct command (without `--name`) |
| q20 | Start Streamlit for Lecture 04 labelling | ○ | Exact command and port 8501 |
| q21 | What do we do in the Lecture 09 exercise? (not in the index) | ○ | Said not found; general part labelled as general |
| q22 | How do I submit my homework? | △ | Omnicampus and deadline from the Student Guide (true) but nothing on branch, answer.md and PR |

Baseline: ○ 14 / △ 5 / × 3 (22 questions).

- Likely source of the issue: retrieval. English keywords sent to `keyword_search` (substring match) against Japanese materials.
- Failure categories and counts (8 non-○ cases, one primary category each; built from the one-line notes):

| Category | Cases | Count | Stage |
|---|---|---|---|
| Needed chunk not retrieved | q02, q13, q16, q22 | 4 of 22 | Retrieval (query language) |
| Unlabelled outside content | q04 | 1 of 22 | System prompt |
| Missing citation (used materials, declared general knowledge) | q03 | 1 of 22 | Answer basis / citation |
| Information only in a non-visible transcript | q06 | 1 of 22 | Materials / ingestion |
| Gives away homework answers | q10 | 1 of 22 | System prompt |

Cross-cutting, not counted above: all 22 answers (in all three runs) came back in Japanese, although the questions were in English and the prompt's language rule says to answer in the question's language.

## Change and comparison

### Exercise STEP 3 (the given sentence)

- One change: the STEP 3 sentence appended to the "partial or indirect evidence" rule in `_ANSWER_RULES` (`prompt=761a034b` → `fd20d1cf`). I reran all 22 questions.
- Failure case q04 (unlabelled outside content): not fixed. After the change it still gave Settings > Secrets and variables > Codespaces > "New repository secret", which is in no returned chunk, without a supplement label.
- Control q01: ○ → ○.
- Where it did act: q21 now says explicitly that the part after "not found" is a general-knowledge supplement.
- Whole set: ○ 13 / △ 6 / × 3. Same number of ×, but different questions moved. q16 became ○, while q05 (× general-knowledge answer after a single English search) and q14 (only 2 of the 3 ways) got worse. None of these relate to the added sentence; their searches simply used different words in this run. I read this as run-to-run variance in the model's search queries, which is large with this model.

### Homework change (retrieval)

- One change: one sentence added to `_ANSWER_RULES`, right after "always use it before answering to reference relevant course material":
  > The course materials are written mainly in Japanese: when the question is in another language, translate its key terms into Japanese for keyword_search, and also run vector_search.
- Questions compared: q13 (failure, needed chunk not retrieved) and q08 (control, ○ in both earlier runs). I also reran all 22 to look for regressions.
- Before (`prompt=761a034b`):
  - q13: two English keyword searches ("Lecture 05 search database pages"), no Lecture 05 chunk, answer "not in the materials" plus general advice. ×
  - q08: five criteria, lecture marker checked by code, 1 citation. ○
- After (`prompt=0ef55b99`):
  - q13: keyword search with Japanese terms plus a vector search; the Lecture 05 exercise slide was returned; answer "Lectures 01-03, 214 pages (all 9 documents are 438 pages)", 2 citations. ○
  - q08: same five criteria and the same code-checked item, now with a short description of each criterion, 3 citations. ○ (no regression)
- Differences on all 22 questions:

| | Baseline | Retrieval change |
|---|---|---|
| ○ / △ / × | 14 / 5 / 3 | 17 / 4 / 1 |
| Searches (keyword / vector) | 44 / 4 | 31 / 12 |
| Searches containing Japanese | 12 of 48 | 25 of 43 |
| Citations shown | 23 | 37 |
| Total seconds | 75.2 | 150.1 |
| Input / output tokens | 525,650 / 7,001 | 374,348 / 7,765 |

All four "needed chunk not retrieved" cases improved: q13 and q16 → ○, q02 and q22 → △ (q02 now states "any one level completes it", q22 now describes answer.md and push). q04 and q06 also became ○ because the right Lecture 01 and Lecture 02 chunks were found. Only q19 got worse (○ → △): the generated command had a garbled `--name` flag. q10 is still × (this change does not touch it).

## Homework

- Level: Implementation (22 questions, one category, one change, failure and control compared before and after; plus the exercise STEP 3 change).
- Hypothesis: the largest category, "needed chunk not retrieved" (4 of 22, including q16, the same failure type as the lecture's q09 example), comes from the retrieval stage, not from the materials or the answer stage. The needed chunks exist in the index (I checked the blocks table: the Lecture 05 slide with "214 pages" and the Lecture 07 slide with "do the 4 levels in order"). But the model searches with the English words of the question, 44 of 48 searches are `keyword_search`, and `keyword_search` is a substring match, so English words only hit the bilingual Student Guide and Quri guide, which then fill the 5 result slots. Vector search, which works across languages, was used in only 4 of 22 baseline traces. The system prompt never says the materials are in Japanese.
- Results: q13 × → ○, control q08 ○ → ○. On all 22: × 3 → 1, ○ 14 → 17, no new ×, citations 23 → 37, input tokens -29 %, but total time doubled (75 s → 150 s), so the fix has a latency cost.
- Observations and questions:
  - The exercise STEP 3 sentence did not fix its target case (q04). The retrieval sentence fixed q04 instead, because the correct Lecture 01 chunk was finally returned. Some "unlabelled outside content" may be a retrieval problem in disguise: the model fills gaps when the right chunk is missing.
  - Variance is large. In the STEP 3 run, three answers changed category for reasons unrelated to the change. Each condition was run once, so the 2-case comparison isolates the cause, but a claim about overall quality needs repeated runs (or the fixed evaluation in the next unit).
  - Every answer was in Japanese despite English questions. That is the next candidate for one change (the language rule), measured separately.
  - q10 shows the homework rule does not cover code that appears in an official commentary slide. Should Quri treat published solution slides as shareable?
  - What I verified myself: I checked every rating against the returned chunks in the trace and, for the retrieval failures, confirmed the needed text exists in the index. I used an AI assistant to write the runner scripts and to help draft this file.
