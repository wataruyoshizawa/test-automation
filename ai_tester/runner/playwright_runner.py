from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import os
from pathlib import Path

from playwright.sync_api import sync_playwright, Page


@dataclass
class RunnerConfig:
    headless: bool
    base_url: str


def _resolve_url(base_url: str, target: str) -> str:
    # target が絶対URLならそのまま、相対なら base_url と結合
    if target.startswith("http://") or target.startswith("https://"):
        return target
    if target.startswith("/"):
        return f"{base_url}{target}"
    # 例: "inventory.html" のような相対パス
    if base_url.endswith("/"):
        return base_url + target
    return base_url + "/" + target


def _locator(page: Page, by: Optional[str], selector: str, iframe: Optional[str] = None):
    root = page if not iframe else page.frame_locator(iframe)
    by = by or "css"
    if by == "css":
        return root.locator(selector)
    if by == "text":
        # テキスト一致（部分一致）
        return root.get_by_text(selector, exact=False)
    raise ValueError(f"Unsupported selector engine: {by!r}. Use 'css' or 'text'.")


class PlaywrightRunner:
    def __init__(self, cfg, evidence_paths):
        # 既存 Config をそのまま利用
        self.cfg = cfg
        self.evidence_paths = evidence_paths
        self.always_shot = os.getenv("ALWAYS_SHOT") == "1"

    def run(self, spec) -> List[Dict[str, str]]:
        results: List[Dict[str, str]] = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.cfg.headless)
            context_kwargs: Dict[str, Any] = {}

            # 環境によっては自己署名証明書を許可したい
            if os.getenv("INSECURE_TLS") == "1":
                context_kwargs["ignore_https_errors"] = True

            context = browser.new_context(**context_kwargs)
            # デフォルト待ち時間を延長（要素待ち/ナビゲーション待ちが安定）
            context.set_default_timeout(15000)

            page = context.new_page()

            for sc in spec.screens:
                for fl in sc.flows:
                    case_id = f"{sc.id}.{fl.id}"
                    try:
                        self._run_flow(page, spec.base_url, sc, fl, case_id)
                        results.append({"case_id": case_id, "result": "PASS"})
                    except Exception as e:
                        print(f"[{case_id}] ERROR: {e}")
                        # 最後にスクショを確保（失敗の現場）
                        try:
                            self._shot(page, case_id, 999, "error", "exception")
                        except Exception:
                            pass
                        results.append({"case_id": case_id, "result": "FAIL"})
                        # 続行（次のフローへ）
                        continue

            context.close()
            browser.close()

        return results

    # ---- 内部実装 ----

    def _run_flow(self, page: Page, base_url: str, screen, flow, case_id: str) -> None:
        for i, st in enumerate(flow.steps, start=1):
            action = st.action
            params = dict(st.params or {})
            iframe = params.get("iframe")

            # ログ（どこで止まったか即分かる）
            print(f"[{case_id}] step {i:02d} {action} {params}")

            if action == "goto":
                target = params.get("target", "screen.url")
                if target == "screen.url":
                    target = screen.url
                url = _resolve_url(base_url, target)
                print(f"[{case_id}] GOTO -> {url}")
                page.goto(url, wait_until="networkidle")

            elif action in ("fill", "type"):  # ← type も fill と同等に扱う
                by = params.get("by", "css")
                selector = params["selector"]
                value = params.get("value", "")
                _locator(page, by, selector, iframe).fill(value)

            elif action == "click":
                by = params.get("by", "css")
                selector = params["selector"]
                _locator(page, by, selector, iframe).click()

            elif action == "assert_url":
                expected = params["value"]
                cur = page.url
                if expected not in cur:
                    raise AssertionError(f"URL mismatch: expected contains {expected!r}, actual {cur!r}")

            elif action == "assert_visible":
                by = params.get("by", "css")
                selector = params["selector"]
                _locator(page, by, selector, iframe).wait_for(state="visible")

            elif action == "wait_for":
                by = params.get("by", "css")
                selector = params["selector"]
                state = params.get("state", "visible")  # attached|detached|visible|hidden
                _locator(page, by, selector, iframe).wait_for(state=state)

            elif action == "screenshot":
                name = params.get("name", f"step{i:02d}")
                self._shot(page, case_id, i, "shot", name)

            else:
                raise ValueError(f"Unsupported action: {action!r}")

            # 各ステップ後の自動スクショ（任意）
            if self.always_shot and action != "screenshot":
                self._shot(page, case_id, i, action, "auto")

    def _shot(self, page: Page, case_id: str, order: int, action: str, name: str) -> None:
        path: Path = self.evidence_paths.step_png(case_id, order, action, name)
        page.screenshot(path=str(path), full_page=True)
