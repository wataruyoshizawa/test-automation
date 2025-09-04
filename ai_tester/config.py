from dataclasses import dataclass
from pathlib import Path
import os

@dataclass
class Config:
    # ← ここから「4スペース」インデント
    base_dir: Path = Path(__file__).resolve().parent.parent
    outputs_dir: Path = base_dir / "outputs"
    cases_dir: Path = outputs_dir / "cases"
    evidence_dir: Path = outputs_dir / "evidence"
    logs_dir: Path = outputs_dir / "logs"

    headless: bool = True
    trace: bool = False

    def env(self, key: str, default: str = "") -> str:
        # ← メソッド内は「8スペース」（= クラス4 + 関数4）
        return os.getenv(key, default)
