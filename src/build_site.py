"""블로그 사이트를 만드는 메인 프로그램.

사용법
  python src/build_site.py          # 인증키(DATA_GO_KR_KEY)가 있으면 실제 데이터로
  python src/build_site.py --demo   # 연습용 가짜 데이터로 화면 미리보기
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, str(Path(__file__).parent))
import data_source as ds  # noqa: E402
from analyzer import analyze  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KST = timezone(timedelta(hours=9))


def won(v: float) -> str:
    return f"{v:,.0f}원"


def pct(v: float | None, digits: int = 1) -> str:
    return "-" if v is None else f"{v:+.{digits}f}%"


def num(v: float | None, digits: int = 0) -> str:
    return "-" if v is None else f"{v:,.{digits}f}"


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def collect(names: list[str], key: str | None) -> list[dict]:
    results = []
    for i, name in enumerate(names):
        entry = {"name": name, "slug": None, "error": None, "stock": None, "a": None}
        try:
            if key:
                stock = ds.find_stock(name, key)
                rows = ds.fetch_history(stock, key)
            else:
                stock = ds.demo_stock(name, i)
                rows = ds.demo_history(name)
            entry["stock"] = stock
            entry["slug"] = stock["code"]
            entry["a"] = analyze(rows, CFG)
            print(f"  ✓ {name}: {entry['a']['label']} ({entry['a']['score']}점)")
        except Exception as exc:  # 한 종목이 실패해도 나머지는 계속 만들어요
            entry["slug"] = f"error{i + 1}"
            entry["error"] = str(exc)
            print(f"  ✗ {name}: {exc}")
        results.append(entry)
    return results


def main() -> int:
    global CFG
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="가짜 데이터로 실행")
    parser.add_argument("--out", default=str(ROOT / "site"), help="결과 폴더")
    args = parser.parse_args()

    CFG = load_yaml(ROOT / "config" / "settings.yaml")
    names = load_yaml(ROOT / "config" / "watchlist.yaml")["stocks"]
    key = None if args.demo else ds.get_api_key()
    demo = key is None
    if demo and not args.demo:
        print("! DATA_GO_KR_KEY가 없어서 연습용 데이터로 만들어요.")

    print(f"종목 {len(names)}개 분석 시작 ({'데모' if demo else '실제 데이터'})")
    items = collect(names, key)
    if not demo and not any(i["a"] for i in items):
        print("모든 종목 분석에 실패해서 사이트를 갱신하지 않아요.")
        return 1

    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    (out / "stock").mkdir(parents=True)
    (out / "data").mkdir()
    (out / ".nojekyll").write_text("")

    env = Environment(
        loader=FileSystemLoader(ROOT / "src" / "templates"),
        autoescape=select_autoescape(["html"]),
    )
    env.filters.update(won=won, pct=pct, num=num)
    common = {
        "site": CFG["site"],
        "demo": demo,
        "built_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
    }
    asof_all = sorted({i["a"]["asof"] for i in items if i["a"]})
    asof = asof_all[-1] if asof_all else "-"

    (out / "style.css").write_text(
        env.get_template("style.css.j2").render(d=CFG["design"]), encoding="utf-8"
    )
    (out / "index.html").write_text(
        env.get_template("index.html").render(items=items, asof=asof, root="", **common),
        encoding="utf-8",
    )
    for it in items:
        (out / "stock" / f"{it['slug']}.html").write_text(
            env.get_template("stock.html").render(it=it, root="../", **common),
            encoding="utf-8",
        )

    # 나중에 앱으로 확장할 때 그대로 쓸 수 있는 데이터 파일
    payload = {
        "built_at": common["built_at"],
        "demo": demo,
        "stocks": [
            {"name": i["name"], "stock": i["stock"], "analysis": {k: v for k, v in i["a"].items() if k != "spark"}}
            for i in items
            if i["a"]
        ],
    }
    (out / "data" / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"완료: {out}")
    return 0


CFG: dict = {}

if __name__ == "__main__":
    raise SystemExit(main())
