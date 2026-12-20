"""Turn open-quri traces into a review sheet, and compare two runs.

    python3 summarize.py traces_before.jsonl > review_before.md
    python3 summarize.py traces_after.jsonl > review_after.md
    python3 summarize.py --compare traces_before.jsonl traces_after.jsonl

Traces are matched to questions.jsonl by question text. If a question was sent
more than once in a file, the last trace wins.
"""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def by_question(traces):
    out = {}
    for t in traces:
        out[" ".join(t["question"].split())] = t
    return out


def questions():
    return load(HERE / "questions.jsonl")


def review(path):
    tr = by_question(load(path))
    print(f"# Review sheet for `{Path(path).name}`\n")
    for q in questions():
        t = tr.get(" ".join(q["question"].split()))
        print(f"## {q['id']} ({q['angle']}) {q['question']}\n")
        print(f"- Expected: {q['expected']}")
        print(f"- Criterion: {q['criterion']}")
        if t is None:
            print("- **No trace** (not sent or errored)\n")
            continue
        v = t["versions"]
        print(f"- model={v['model']} prompt={v['system_prompt_sha256'][:12]} "
              f"elapsed={t['elapsed_s']}s in={t['usage']['input_tokens']} out={t['usage']['output_tokens']}")
        for c in t["tool_calls"]:
            print(f"- `{c['name']}` {json.dumps(c['args'], ensure_ascii=False)}")
            for r in c["results"]:
                print(f"    - {r['block_id'][:8]} {r['title']} [{r['retrieval_source']}] "
                      f"{(r.get('excerpt') or '')[:90]!r}")
        b = t["answer_basis"]
        if b.get("declared"):
            print(f"- basis: {b['answer_type']} declared={len(b['declared_ids'])} "
                  f"accepted={len(b['accepted_ids'])} rejected={b['rejected']}")
        else:
            print("- basis: not declared")
        print(f"- citations: {[c['title'] for c in t['citations']]}")
        print("\n```text\n" + t["answer"].strip() + "\n```\n")


def totals(traces):
    return {
        "questions": len(traces),
        "seconds": round(sum(t["elapsed_s"] for t in traces), 1),
        "input_tokens": sum(t["usage"]["input_tokens"] or 0 for t in traces),
        "output_tokens": sum(t["usage"]["output_tokens"] or 0 for t in traces),
        "citations": sum(len(t["citations"]) for t in traces),
        "searches": sum(len(t["tool_calls"]) for t in traces),
    }


def compare(a, b):
    ta, tb = by_question(load(a)), by_question(load(b))
    print("| id | prompt before | prompt after | s before | s after | in before | in after | cites before | cites after |")
    print("|---|---|---|---|---|---|---|---|---|")
    common_a, common_b = [], []
    for q in questions():
        k = " ".join(q["question"].split())
        x, y = ta.get(k), tb.get(k)
        if not (x and y):
            continue
        common_a.append(x)
        common_b.append(y)
        print(f"| {q['id']} | {x['versions']['system_prompt_sha256'][:8]} | {y['versions']['system_prompt_sha256'][:8]} "
              f"| {x['elapsed_s']} | {y['elapsed_s']} | {x['usage']['input_tokens']} | {y['usage']['input_tokens']} "
              f"| {len(x['citations'])} | {len(y['citations'])} |")
    print("\nTotals on questions present in both runs:")
    print("before", totals(common_a))
    print("after ", totals(common_b))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="+")
    p.add_argument("--compare", action="store_true")
    a = p.parse_args()
    compare(*a.files[:2]) if a.compare else review(a.files[0])
