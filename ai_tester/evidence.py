from __future__ import annotations
from datetime import datetime
from pathlib import Path
import re

class EvidencePaths:
    def __init__(self, root: Path):
        base = Path(root)
        if base.exists() and not base.is_dir():
            backup = base.with_name(base.name + "_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S") + ".bak")
            base.replace(backup)
        base.mkdir(parents=True, exist_ok=True)

        self.root = base / datetime.now().strftime("%Y%m%d_%H%M%S")
        self.root.mkdir(parents=True, exist_ok=True)

    def case_dir(self, case_id: str) -> Path:
        p = self.root / case_id
        p.mkdir(parents=True, exist_ok=True)
        return p

    def step_png(self, case_id: str, order: int, action: str, name: str) -> Path:
        safe = re.sub(r'[\\/:*?"<>|]', "_", str(name))
        safe_action = re.sub(r'[\\/:*?"<>|]', "_", str(action))
        return self.case_dir(case_id) / f"{order:02d}_{safe_action}_{safe}.png"
