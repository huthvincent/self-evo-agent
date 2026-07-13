"""Path bootstrap: make skill_opt's `shared` and `gate_common` importable from
the GAA cage scripts. Import this FIRST (before cage_lib/gate_common), because
gate_common applies the tau2 compat patches on import and needs `shared` on
the path.

Also loads skill_opt/.env so LLM_BACKEND=bedrock etc. are set even when run
from the GAA directory.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

SKILL_OPT = Path("/mnt/efs/tsfm/rui/skill_opt")
GAA = Path("/mnt/efs/tsfm/rui/GAA")

for p in (str(SKILL_OPT), str(SKILL_OPT / "REPLAY" / "script")):
    if p not in sys.path:
        sys.path.insert(0, p)

# Ensure bedrock backend even if the shell env is thin (shared.llm also loads
# skill_opt/.env, but set the essentials defensively).
os.environ.setdefault("LLM_BACKEND", "bedrock")
os.environ.setdefault("AWS_REGION", os.environ.get("AWS_REGION", "us-east-1"))

from dotenv import load_dotenv  # noqa: E402
load_dotenv(SKILL_OPT / ".env")
