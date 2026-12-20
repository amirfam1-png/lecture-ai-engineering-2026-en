"""Send the Lecture 09 evaluation questions to a running open-quri demo-api.

Each question goes to a NEW thread with course scope, the same as asking from the
course screen. The demo-api writes one trace line per answered question to
apps/demo-api/data/traces.jsonl; this script only drives the questions.

Standard library only. Run it from anywhere while `pnpm dev` is running:

    python3 run_questions.py                    # all questions
    python3 run_questions.py --only q01 q16     # just these (e.g. resend errors)
    python3 run_questions.py --wait 35          # seconds between questions

On the Gemini free tier keep --wait at 30 or more (about 2 questions per minute).
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent


def get_json(base: str, path: str):
    with urllib.request.urlopen(base + path, timeout=30) as r:
        return json.load(r)


def pick_course(base: str, wanted: str | None) -> str:
    courses = get_json(base, "/v1/users/me/courses")
    slugs = [c["slug"] for c in courses]
    if not slugs:
        sys.exit("No courses in the index. Is apps/demo-api/data/index.sqlite in place?")
    if wanted:
        if wanted not in slugs:
            sys.exit(f"Course {wanted!r} not found. Available: {slugs}")
        return wanted
    for s in slugs:
        if "aie" in s.lower():
            return s
    return slugs[0]


def ask(base: str, course: str, question: str) -> tuple[bool, str, str]:
    """Return (ok, answer_text, error_message)."""
    body = json.dumps(
        {
            "message": question,
            "thread_id": None,
            "request_token": str(uuid.uuid4()),
            "scope": {"type": "course", "course_slug": course},
        }
    ).encode()
    req = urllib.request.Request(
        base + "/v1/chat",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
        method="POST",
    )
    text, error = [], ""
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    ev = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                t = ev.get("type", "")
                if t == "text-delta":
                    text.append(ev.get("delta", ""))
                elif t == "error" or "error" in t:
                    error = json.dumps(ev, ensure_ascii=False)
    except urllib.error.HTTPError as e:
        return False, "", f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}"
    except Exception as e:  # network, timeout
        return False, "", repr(e)
    answer = "".join(text)
    return (bool(answer) and not error), answer, error


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="http://localhost:8001")
    p.add_argument("--questions", default=str(HERE / "questions.jsonl"))
    p.add_argument("--only", nargs="*", help="question ids to send, e.g. q01 q16")
    p.add_argument("--course", help="course slug (default: the one containing 'aie')")
    p.add_argument("--wait", type=float, default=30.0, help="seconds between questions")
    p.add_argument("--log", default=str(HERE / "run_log.jsonl"))
    a = p.parse_args()

    qs = [json.loads(l) for l in Path(a.questions).read_text(encoding="utf-8").splitlines() if l.strip()]
    if a.only:
        qs = [q for q in qs if q["id"] in set(a.only)]
    course = pick_course(a.base, a.course)
    print(f"course={course}  questions={len(qs)}  wait={a.wait}s")

    failed = []
    with open(a.log, "a", encoding="utf-8") as log:
        for i, q in enumerate(qs):
            t0 = time.time()
            ok, answer, err = ask(a.base, course, q["question"])
            dt = time.time() - t0
            status = "ok" if ok else "ERROR"
            print(f"[{i + 1}/{len(qs)}] {q['id']} {status} {dt:.1f}s  {err[:120]}")
            log.write(json.dumps({"id": q["id"], "question": q["question"], "ok": ok,
                                  "error": err, "seconds": round(dt, 1), "answer": answer},
                                 ensure_ascii=False) + "\n")
            if not ok:
                failed.append(q["id"])
            if i < len(qs) - 1:
                time.sleep(a.wait)
    if failed:
        print("\nResend these (errors leave no trace):")
        print("  python3 run_questions.py --only " + " ".join(failed))


if __name__ == "__main__":
    main()
