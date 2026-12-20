"""Apply (or revert) the one STEP 3 change to open-quri's system prompt.

    python3 apply_change.py /path/to/open-quri           # apply
    python3 apply_change.py /path/to/open-quri --revert  # undo
"""

import sys
from pathlib import Path

REL = "packages/chat-core/src/quri_chat_core/infrastructure/pydantic_ai_engine.py"
OLD = '"and separate the material-grounded part from the general-knowledge supplement.\\n"'
ADDED = (
    " Even when the materials support most of the answer, label any step, command, or "
    "recommendation that does not appear in the retrieved materials as a general-knowledge supplement."
)
NEW = OLD[:-3] + ADDED + '\\n"'

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
f = root / REL
s = f.read_text(encoding="utf-8")
if "--revert" in sys.argv:
    if NEW not in s:
        sys.exit("Change not present; nothing to revert.")
    f.write_text(s.replace(NEW, OLD), encoding="utf-8")
    print("Reverted.")
else:
    if NEW in s:
        sys.exit("Already applied.")
    if s.count(OLD) != 1:
        sys.exit("Target line not found exactly once; edit by hand per problem.md STEP 3.")
    f.write_text(s.replace(OLD, NEW), encoding="utf-8")
    print("Applied. demo-api restarts on save; check prompt= changes in the next trace.")
