"""주가 흐름 분석: 수익률, 이동평균, 거래량, 52주 위치 → 0~100 방향 점수."""
from __future__ import annotations

from statistics import mean


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _ret(closes: list[float], n: int) -> float | None:
    if len(closes) <= n or not closes[-1 - n]:
        return None
    return (closes[-1] / closes[-1 - n] - 1) * 100


def _tone(contribution: float, weight: float) -> str:
    if contribution >= weight * 0.2:
        return "up"
    if contribution <= -weight * 0.2:
        return "down"
    return "flat"


def _spark(closes: list[float], width: int = 300, height: int = 70) -> str:
    lo, hi = min(closes), max(closes)
    span = (hi - lo) or 1.0
    step = width / max(len(closes) - 1, 1)
    pts = [
        f"{i * step:.1f},{height - (c - lo) / span * (height - 6) - 3:.1f}"
        for i, c in enumerate(closes)
    ]
    return " ".join(pts)


def analyze(rows: list[dict], cfg: dict) -> dict:
    rows = sorted(rows, key=lambda r: r["date"])
    if len(rows) < 6:
        raise ValueError("시세 데이터가 너무 적어요 (최소 6거래일 필요)")

    a = cfg["analysis"]
    w, scales = a["weights"], a["scales"]
    closes = [r["close"] for r in rows]
    vols = [r["volume"] for r in rows]
    last, prev = rows[-1], rows[-2]

    rets = {n: _ret(closes, n) for n in (5, 20, 60)}
    ma20 = mean(closes[-20:]) if len(closes) >= 20 else None
    ma60 = mean(closes[-60:]) if len(closes) >= 60 else None
    vol_ratio = (
        mean(vols[-5:]) / mean(vols[-20:])
        if len(vols) >= 20 and mean(vols[-20:])
        else None
    )
    window = closes[-250:]
    hi52, lo52 = max(window), min(window)
    pos52 = (closes[-1] - lo52) / (hi52 - lo52) * 100 if hi52 > lo52 else 50.0

    score = 50.0
    facts: list[dict] = []

    labels = {5: "최근 1주(5거래일)", 20: "최근 1개월(20거래일)", 60: "최근 3개월(60거래일)"}
    for n, key in ((5, "ret_5d"), (20, "ret_20d"), (60, "ret_60d")):
        r = rets[n]
        if r is None:
            continue
        c = _clamp(r / scales[key], -1, 1) * w[key]
        score += c
        verb = "올랐어요" if r > 0 else "내렸어요" if r < 0 else "제자리예요"
        facts.append({"tone": _tone(c, w[key]), "text": f"{labels[n]} 동안 {r:+.1f}% {verb}."})

    if ma20 is not None:
        if closes[-1] > ma20:
            score += w["above_ma20"]
            facts.append({"tone": "up", "text": "현재가가 20일 평균선 위에 있어요. 단기 흐름이 살아 있다는 뜻이에요."})
        elif closes[-1] < ma20:
            score -= w["above_ma20"]
            facts.append({"tone": "down", "text": "현재가가 20일 평균선 아래에 있어요. 단기 흐름이 약하다는 뜻이에요."})
        else:
            facts.append({"tone": "flat", "text": "현재가가 20일 평균선과 같은 자리에 있어요."})
    if ma20 is not None and ma60 is not None:
        if ma20 > ma60:
            score += w["ma20_over_ma60"]
            facts.append({"tone": "up", "text": "20일 평균선이 60일 평균선보다 위에 있어요. 중기 흐름도 오르는 쪽이에요."})
        elif ma20 < ma60:
            score -= w["ma20_over_ma60"]
            facts.append({"tone": "down", "text": "20일 평균선이 60일 평균선보다 아래에 있어요. 중기 흐름은 내리는 쪽이에요."})
        else:
            facts.append({"tone": "flat", "text": "20일 평균선과 60일 평균선이 같은 자리에 있어요."})
    if vol_ratio is not None:
        surge = vol_ratio >= a["volume_surge_ratio"]
        r5 = rets[5]
        if surge and r5 is not None and abs(r5) >= 1:
            sign = 1 if r5 > 0 else -1
            score += sign * w["volume_boost"]
            facts.append(
                {
                    "tone": "up" if sign > 0 else "down",
                    "text": f"최근 5일 거래량이 평소(20일 평균)의 {vol_ratio:.1f}배예요. "
                    + ("오르는 힘에 관심이 실렸어요." if sign > 0 else "내리는 쪽에 거래가 몰렸어요."),
                }
            )
        elif surge:
            facts.append(
                {
                    "tone": "flat",
                    "text": f"최근 5일 거래량이 평소의 {vol_ratio:.1f}배로 늘었지만, 주가 방향은 뚜렷하지 않아요.",
                }
            )
        else:
            facts.append(
                {"tone": "flat", "text": f"거래량은 평소 수준이에요 (20일 평균의 {vol_ratio:.1f}배)."}
            )
    facts.append(
        {
            "tone": "flat",
            "text": f"최근 1년 가격 범위에서 아래서부터 {pos52:.0f}% 지점이에요. "
            + ("고점 근처예요." if pos52 >= 80 else "저점 근처예요." if pos52 <= 20 else "중간 어디쯤이에요."),
        }
    )

    score = _clamp(score, 0, 100)
    th = a["thresholds"]
    if score >= th["up"]:
        label, tone = "상승 분위기", "up"
        summary = "주가 흐름은 전반적으로 오르는 쪽이에요."
    elif score <= th["down"]:
        label, tone = "하락 분위기", "down"
        summary = "주가 흐름은 전반적으로 내리는 쪽이에요."
    else:
        label, tone = "엇갈림", "flat"
        summary = "오르는 신호와 내리는 신호가 섞여 있어서 방향이 뚜렷하지 않아요."

    return {
        "asof": last["date"],
        "close": last["close"],
        "change": last["close"] - prev["close"],
        "change_pct": (last["close"] / prev["close"] - 1) * 100 if prev["close"] else 0.0,
        "returns": {f"{n}d": rets[n] for n in (5, 20, 60)},
        "ma20": ma20,
        "ma60": ma60,
        "vol_ratio": vol_ratio,
        "hi52": hi52,
        "lo52": lo52,
        "pos52": pos52,
        "score": round(score, 1),
        "label": label,
        "tone": tone,
        "summary": summary,
        "facts": facts,
        "spark": _spark(closes[-60:]),
    }
