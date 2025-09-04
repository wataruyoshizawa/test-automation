from __future__ import annotations

from openpyxl import Workbook
from datetime import datetime
from pathlib import Path
from typing import List
from .parser import Spec, Step


HEADERS = [
    "CaseID",
    "Priority",
    "Preconditions",
    "Steps",
    "Expected",
    "Data",
    "Owner",
    "Automated",
    "Result",
    "EvidencePath",
]


def _steps_to_text(steps: List[Step]) -> str:
    lines = []
    for i, st in enumerate(steps, 1):
        target = (
            st.params.get("target")
            or st.params.get("selector")
            or st.params.get("name")
            or "-"
        )
        lines.append(f"{i}. {st.action} → {target}")
    return "\n".join(lines)


def _expected_from_steps(steps: List[Step]) -> str:
    for st in reversed(steps):
        if str(st.action).startswith("assert"):
            return f"{st.action}:{st.params.get('value', '')}"
    return "(none)"


def create_cases(spec: Spec, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = out_dir / f"cases_{ts}.xlsx"

    wb = Workbook()
    ws = wb.active
    ws.title = "TestCases"
    ws.append(HEADERS)

    for sc in spec.screens:
        for fl in sc.flows:
            case_id = f"{sc.id}.{fl.id}"
            ws.append([
                case_id,
                fl.priority,
                f"goto {sc.url}",
                _steps_to_text(fl.steps),
                _expected_from_steps(fl.steps),
                "(masked)",
                "AI-Tester",
                True,
                "",
                "",
            ])

    wb.save(path)
    return path
