import os
import sys
import yaml
import time
import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright
from ai_tester.input_schema import validate

# スクリプトのある場所を基準に evidence フォルダを作成
BASE_DIR = Path(__file__).resolve().parent.parent  # ← repo/ を基準にする

def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)

def take_screenshot(page, out_dir, name):
    try:
        out_path = (out_dir / f"{name}.png").resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out_path))
        if out_path.exists():
            print(f"[INFO] Screenshot saved: {out_path}")
        else:
            print(f"[ERROR] Screenshot NOT saved (no file): {out_path}")
    except Exception as e:
        print(f"[ERROR] Screenshot failed: {e}")

def run_step(page, step, out_dir, step_index):
    """正常系モード: 各ステップ実行 + 必ずスクショ保存"""
    action = step.get("action")
    print(f"[DEBUG] step {step_index} action={action}")

    if action in ["goto", "navigate"]:
        url = step["target"]
        print(f"[DEBUG] Navigating to: {url}")
        try:
            response = page.goto(url, timeout=60000, wait_until="networkidle")
            if response:
                print(f"[DEBUG] Response status: {response.status}")
            else:
                print("[DEBUG] No response object returned")
            print(f"[DEBUG] Current page URL after goto: {page.url}")
        except Exception as e:
            print(f"[ERROR] goto failed: {e}")

    elif action == "fill":
        page.fill(step["selector"], step["value"])
    elif action == "click":
        try:
            page.click(step["selector"])
        except Exception as e:
            print(f"[WARN] Normal click failed, trying force click: {e}")
            page.locator(step["selector"]).click(force=True)
    elif action == "assert_url":
        assert step["value"] in page.url, f"URL not matched: {page.url}"
    elif action == "assert_text":
        text = page.inner_text(step["selector"])
        assert step["value"] in text, f"Text not matched: {text}"
    elif action == "screenshot":
        take_screenshot(page, out_dir, step.get("name", f"manual_{step_index}"))
    else:
        print(f"[WARN] Unknown action: {action}")

    # ★ 各ステップ後に必ずスクショ
    auto_name = f"step{step_index:02d}_{action}"
    take_screenshot(page, out_dir, auto_name)

def run_flow(page, flow, base_url, out_dir, screen_url=None):
    print(f"\n[FLOW] Start: {flow['id']}")
    for i, step in enumerate(flow.get("steps", []), start=1):
        if step.get("action") in ["goto", "navigate"] and step.get("target") == "screen.url":
            step["target"] = base_url + (screen_url or "/")
        run_step(page, step, out_dir, i)
    print(f"[FLOW] End: {flow['id']}")

def run_all(yaml_file, headed=True):
    raw = load_yaml(yaml_file)
    validate(raw)

    # 実行ごとに outputs/evidence/yyyymmdd_HHMMSS を作成
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = BASE_DIR / "outputs" / "evidence" / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"[DEBUG] Evidence dir: {out_dir}")

    base_url = raw["meta"]["base_url"]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=200)
        context = browser.new_context()
        page = context.new_page()

        for screen in raw["screens"]:
            print(f"\n[SCREEN] {screen['id']} - {screen['name']}")
            screen_url = screen.get("url", "/")
            for flow in screen.get("flows", []):
                run_flow(page, flow, base_url, out_dir, screen_url)

        print("\n[INFO] Flows finished. Keeping browser open for debugging...")
        input("Press Enter to close browser...")
        browser.close()

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m scripts.run_all <yaml_file> [--headed]")
        return 1

    yaml_file = sys.argv[1]
    run_all(yaml_file, headed=True)  # 常にブラウザ表示
    return 0

if __name__ == "__main__":
    sys.exit(main())
