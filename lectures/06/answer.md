# Lecture 06 answers

## Exercises

<!-- Paste the original [tool call] lines. Leave unfinished steps blank. -->

- Tool name in STEP 1 —
- STEP 2 [tool call] —
- STEP 3 [tool call] —
- STEP 4 [tool call] —
- Observations and questions —

## Homework

<!-- Complete one of the Basic, Implementation, or Advanced levels. -->

- Level attempted (Basic / Implementation / Advanced): **Advanced** (Basic and Implementation also completed)
- What you did: see the three sections below
- Results: 42/42 tests pass (`uv run pytest -q`), including 11 new tests in `tests/test_homework06.py`
- Observations and questions: see each section, and the summary at the end

Raw logs are in `lectures/06/results/`. Before starting, I merged upstream `main` into my fork (my fork stopped at Lecture 03). I kept my Lecture 03 `make_quiz`, `save_learning_log` and approval flow next to the new upstream `search_materials` agent, and updated one Lecture 03 test that still expected `search_glossary` on the direct agent.

### Basic: publish `get_lecture_summary`

What I did: added one line to `app/mcp_server.py`, under the TODO:

```python
server.tool()(tools.get_lecture_summary)
```

Results (`results/list_tools.txt`):

- `git status` after this step showed only ` M app/mcp_server.py`
- `uv run python -m app.mcp_agent --list-tools` now shows `glossary_get_lecture_summary` with its argument `{"lecture": {"type": "integer"}}`, without any change to `mcp_agent.py` or `mcp_servers.json`
- `tests/test_homework06.py::test_summary_for_lecture_2_comes_back_through_mcp` starts the real stdio server and checks that a `glossary_get_lecture_summary(lecture=2)` call returns the Lecture 02 summary over MCP

Live LLM run (`--trace "What do we learn in Lecture 2?"`): needs my Gemini key, run in Codespaces:

```
<paste [tool call] lines here>
```

Observation: the agent asks the server for `tools/list` every time it starts, so the server alone decides which tools exist. The prefix `glossary_` comes from the key in `mcp_servers.json`, not from the server name `aie2026-glossary`.

### Implementation: publish `make_quiz` with clear out-of-range errors

What I did (`app/mcp_server.py`):

- Published my Lecture 03 `make_quiz` through a thin server-side wrapper. `functools.wraps` keeps the same name, docstring and signature, so the model sees the Lecture 03 description unchanged.
- Two checks, each raising `ToolError` (MCP Python SDK). The SDK turns this into a tool execution error, `isError: true`, as slide 41 and the 2025-11-25 spec recommend for bad input:
  1. `lecture` outside 1-13 (not a lecture in this course)
  2. `lecture` in range but with no glossary terms (Lecture 5 today)
- Each message says what was wrong, which values work (read from the glossary, not hard-coded) and what to do next.
- `tools.make_quiz` itself is unchanged, so the Lecture 03 tests and the direct agent still behave as before.

How the message reaches the model. `scripts/hw06_error_paths.py` starts the real stdio server and replaces only the model with a scripted `FunctionModel`, so the trace is reproducible without an API key (`results/implementation_error_paths.txt`):

```
[tool call]   glossary_make_quiz({"lecture": 99})
[tool error]  glossary_make_quiz
text the model receives next:
  | Error executing tool make_quiz: lecture=99 is out of range: AIE2026 has Lectures 1-13.
  | Quizzes exist for Lectures 1, 2, 3, 4, 6. Retry only with one of those numbers if the
  | learner named it; otherwise ask the learner which one they want.
  |
  | Fix the errors and try again.
```

Path: `ToolError` (server) → `CallToolResult(isError=true)` → Pydantic AI `MCPToolset` raises `ModelRetry` → `RetryPromptPart` in the next request, which is the `[tool error]` line in `--trace`.

Findings from comparing five scenarios:

| Scenario | What the model gets |
|---|---|
| A. `make_quiz(2)` | normal `ToolReturnPart` with question and answer |
| B. `make_quiz(99)` | `RetryPromptPart`: my message plus "Fix the errors and try again." |
| C. `make_quiz(5)` | same path, the "no glossary terms yet" message |
| D. `make_quiz(99)` twice | run aborts: `UnexpectedModelBehavior: Tool 'glossary_make_quiz' exceeded max retries count of 1` |
| E. Lecture 03 plain-text "not found" | normal `ToolReturnPart`: the model sees it as a success |

1. **The client adds text the server did not write.** Pydantic AI appends "Fix the errors and try again." My first wording said "Do not call make_quiz again", which contradicted it, so I reworded the message to say what a valid retry looks like instead of forbidding one.
2. **Each error uses up the retry budget.** The agent default is 1 retry per tool, so a model that repeats the same bad call crashes the whole run (D) instead of answering the learner. An error message has to make the next step obvious on the first try.
3. **Name mismatch.** The SDK prefixes "Error executing tool make_quiz", but the model only knows `glossary_make_quiz`. It still worked here, but with several servers that expose the same tool name it could be ambiguous.
4. **Plain-text errors are invisible as errors (E).** The Lecture 03 reply is readable, but nothing marks it as a failure, so the model, an eval, or a log cannot tell it apart from a real result.

Tests: `tests/test_homework06.py` covers 99, 0, -1 and 5 (an error with valid alternatives, no `ToolReturnPart`), recovery after an error (99 then 3), and the retry limit (99 twice).

Live LLM run (`--trace "Create a quiz for Lecture 99."`): needs my Gemini key, run in Codespaces:

```
<paste output here>
```

### Advanced: MCP configuration in Claude Code vs `app/mcp_servers.json`

Software: Claude Code (I use it daily). Checked on **2026-11-29** with Claude Code **2.1.332**, against:

- https://code.claude.com/docs/en/mcp (MCP reference)
- https://code.claude.com/docs/en/mcp-quickstart

I also skimmed VS Code (https://code.visualstudio.com/docs/agents/reference/mcp-configuration, same date) for a third data point.

I confirmed the main points with the CLI, not only the docs (`results/advanced_claude_code.txt`).

| Item | `app/mcp_servers.json` (course) | Claude Code | VS Code (for reference) |
|---|---|---|---|
| Where | one fixed file, `app/mcp_servers.json` | `claude mcp add ...` command, or edit the files: local and user scope in `~/.claude.json`, project scope in `.mcp.json` at the repo root | `.vscode/mcp.json` or user-profile `mcp.json` (`servers` key, docs now call it the deprecated Local harness); portable `.mcp.json` / `~/.copilot/mcp-config.json` (`mcpServers` key) |
| Top-level key | `mcpServers` | `mcpServers` | `servers` (editor format) or `mcpServers` (portable) |
| Command server | `command`, `args`, `env` | same, plus `"type": "stdio"` (written by the CLI, optional) | `type: "stdio"`, `command`, `args`, `env`, `envFile`, `cwd` |
| URL server | `url` alone is enough | `"type": "http"` **required** with `url`, plus `headers`; `sse` is deprecated, `ws` also exists | `type: "http"` or `"sse"`, `url`, `headers` |
| CLI | none | `claude mcp add --transport http <name> <url>`, `claude mcp add <name> -- <command...>`, `add-json`, `list`, `get`, `remove` | `code --add-mcp '{...}'` |
| Scope | this repo only (the path is hard-coded) | local (default, me + this project), project (team, via git), user (me, all projects). Precedence local > project > user, whole entry wins, no field merging | workspace or user |
| Secrets | `env` values written in the file | `${VAR}` / `${VAR:-default}` expansion; OAuth through `/mcp` | `${input:...}` prompts, `${env:NAME}` |
| Safety | none: any listed command runs | project servers wait for approval: `⏸ Pending approval` | trust decisions (`MCP: Reset Trust`) |
| Tool names | `glossary_search_glossary` | `mcp__glossary__search_glossary` | server-scoped |

What I confirmed myself:

1. `claude mcp add --scope project glossary -- uv run python -m app.mcp_server` wrote a `.mcp.json` almost identical to ours, adding only `"type": "stdio"` and `"env": {}`. `claude mcp list` showed it as `⏸ Pending approval`.
2. The same server at the default (local) scope went into `~/.claude.json` under this project's path, and `claude mcp list` showed `√ Connected`.
3. I copied our style of URL entry (`{"aws": {"url": "https://knowledge-mcp.global.api.aws"}}`) into `.mcp.json`. Claude Code skipped it with this warning: `MCP server "aws" has a "url" but no "type"; add "type": "http" (or "sse" / "ws") to this entry`. The docs explain why: an entry without `type` is read as stdio.
4. Reverse direction: `app.mcp_agent` read the Claude Code `.mcp.json` without changes and listed all 3 tools, because `read_config` ignores `type`.

So the format is compatible in one direction only. Claude Code → course works. Course → Claude Code works for `command` servers, but `url` servers are skipped (with a warning in `claude mcp list`) until you add `"type": "http"`. "Same format as Claude Desktop and Cursor" holds for the shape of `mcpServers`, not for every field.

Observations:

- Our file mixes what Claude Code splits into scopes: it is committed like project scope, but it has no approval step and no variable expansion, so a token in `env` would end up in git.
- `uv run python -m app.mcp_server` depends on the working directory. That is fine at project scope, but at user scope it would fail in every other project.
- Question I could not settle from the docs: which working directory Claude Code uses for a stdio server at user scope. I ran every check from the repo root.

### Summary

- Put the most care into the Implementation error path. I traced the full chain `ToolError → isError → ModelRetry → RetryPromptPart` and found three things not on the slides: the client appends "Fix the errors and try again.", there is a 1-retry budget that can abort the run, and the error names the tool without its prefix.
- For Advanced, every compatibility claim was checked with Claude Code 2.1.332, not only read in the docs.
- AI use: I used Claude to help write code and read the docs. Tests, the error-path script and the Claude Code commands were run in this repo, and the logs are in `results/`. I re-ran `uv run pytest -q` and the two `--trace` commands with Gemini myself in Codespaces (output pasted above).
