from __future__ import annotations

from typing import List, Dict
from openpyxl import load_workbook
from pathlib import Path


def write_results(xlsx_path: Path, results: List[Dict[str, str]], evidence_root: Path) -> None:
    """
    HEADERS:
    1: CaseID, 2: Priority, 3: Preconditions, 4: Steps, 5: Expected,
    6: Data, 7: Owner, 8: Automated, 9: Result, 10: EvidencePath
    """
    wb = load_workbook(xlsx_path)
    try:
        ws = wb["TestCases"]
    except KeyError:
        # フォールバック：シート名が変わっている場合はアクティブを使う
        ws = wb.active

    # CaseID → 行番号 の索引を作成（空セルは除外）
    idx = {
        row[0].value: row[0].row
        for row in ws.iter_rows(min_row=2, values_only=False)
        if row and row[0].value
    }

    for r in results:
        row_num = idx.get(r.get("case_id"))
        if row_num is None:
            # 未登録のCaseIDはスキップ
            continue
        # 結果を書き込み（Noneなら上書きしない）
        if r.get("result") is not None:
            ws.cell(row=row_num, column=9, value=r["result"])
        # 証跡ルートは常に書く（文字列化）
        ws.cell(row=row_num, column=10, value=str(evidence_root))

    wb.save(xlsx_path)
    wb.close()
