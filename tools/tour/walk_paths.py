"""Keep the two walk productions fully separate, including intermediate frames."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
REV=os.getenv("WALK_REVISION","v1")
if REV not in ("v1","v2"):
    raise ValueError(REV)
suffix="" if REV=="v1" else "-v2"
W=ROOT/"work"/("walk"+suffix)
OUT=ROOT/"renders"/("ground-walk"+suffix)
