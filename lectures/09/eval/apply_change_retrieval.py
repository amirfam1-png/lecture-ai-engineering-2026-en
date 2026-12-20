"""Implementation change (retrieval hypothesis): one sentence added to _ANSWER_RULES.

    python3 apply_change_retrieval.py /path/to/open-quri [--revert]
"""
import sys
from pathlib import Path

REL = "packages/chat-core/src/quri_chat_core/infrastructure/pydantic_ai_engine.py"
OLD = '"to reference relevant course material.\\n"'
ADDED = (
    " The course materials are written mainly in Japanese: when the question is in another "
    "language, translate its key terms into Japanese for keyword_search, and also run vector_search."
)
NEW = OLD[:-3] + ADDED + '\\n"'
f = Path(sys.argv[1]) / REL
s = f.read_text(encoding="utf-8")
if "--revert" in sys.argv:
    f.write_text(s.replace(NEW, OLD), encoding="utf-8"); print("Reverted.")
else:
    assert s.count(OLD) == 1, "anchor not found exactly once"
    f.write_text(s.replace(OLD, NEW), encoding="utf-8"); print("Applied retrieval change.")
