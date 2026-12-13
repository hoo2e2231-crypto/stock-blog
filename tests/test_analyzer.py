import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from analyzer import analyze  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text(encoding="utf-8"))


def make_rows(closes, vol=1000.0):
    return [
        {"date": f"2026-01-{i + 1:02d}" if i < 28 else f"2026-02-{i - 27:02d}",
         "open": c, "high": c, "low": c, "close": c, "volume": vol}
        for i, c in enumerate(closes)
    ]


def test_steady_rise_is_up():
    a = analyze(make_rows([100 + i for i in range(80)]), CFG)
    assert a["tone"] == "up" and a["score"] >= CFG["analysis"]["thresholds"]["up"]


def test_steady_fall_is_down():
    a = analyze(make_rows([200 - i for i in range(80)]), CFG)
    assert a["tone"] == "down" and a["score"] <= CFG["analysis"]["thresholds"]["down"]


def test_flat_is_mixed():
    a = analyze(make_rows([100.0] * 80), CFG)
    assert a["tone"] == "flat"


def test_too_few_rows_raises():
    try:
        analyze(make_rows([1, 2, 3]), CFG)
    except ValueError:
        return
    raise AssertionError("ValueError expected")
