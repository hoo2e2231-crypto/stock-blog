"""주가 데이터 수집 모듈.

실제 데이터: 공공데이터포털 '금융위원회_주식시세정보' (일별 종가 기준, 실시간 아님)
인증키가 없으면 연습용 가짜 데이터(데모 모드)로 동작해요.
"""
from __future__ import annotations

import os
import random
import time
import zlib
from datetime import date, timedelta
from urllib.parse import unquote

import requests

BASE_URL = (
    "https://apis.data.go.kr/1160100/service/GetStockSecuritiesInfoService/"
    "getStockPriceInfo"
)


class DataSourceError(Exception):
    """데이터를 가져오지 못했을 때 발생해요."""


class StockNotFound(DataSourceError):
    """종목명을 찾지 못했을 때 발생해요."""


def get_api_key() -> str | None:
    key = os.environ.get("DATA_GO_KR_KEY", "").strip()
    return key or None


def _call(params: dict, key: str, retries: int = 3) -> list[dict]:
    query = {"serviceKey": unquote(key), "resultType": "json", **params}
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            resp = requests.get(BASE_URL, params=query, timeout=30)
            resp.raise_for_status()
            body = resp.json()["response"]
            header = body["header"]
            if header.get("resultCode") != "00":
                raise DataSourceError(
                    f"API 오류: {header.get('resultCode')} {header.get('resultMsg')}"
                )
            items = body["body"].get("items") or {}
            rows = items.get("item", []) if isinstance(items, dict) else []
            return [rows] if isinstance(rows, dict) else rows
        except DataSourceError:
            raise
        except (requests.RequestException, ValueError, KeyError) as exc:
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise DataSourceError(f"데이터 요청에 실패했어요: {last_error}")


def _yyyymmdd(d: date) -> str:
    return d.strftime("%Y%m%d")


def _normalize(item: dict) -> dict:
    d = item["basDt"]
    return {
        "date": f"{d[:4]}-{d[4:6]}-{d[6:]}",
        "open": float(item["mkp"]),
        "high": float(item["hipr"]),
        "low": float(item["lopr"]),
        "close": float(item["clpr"]),
        "volume": float(item["trqu"]),
    }


# ---------------------------------------------------------------- 실제 데이터
def find_stock(name: str, key: str) -> dict:
    """종목명으로 종목 정보(단축코드, ISIN, 시장)를 찾아요."""
    today = date.today()
    window = {
        "beginBasDt": _yyyymmdd(today - timedelta(days=14)),
        "endBasDt": _yyyymmdd(today + timedelta(days=1)),
        "numOfRows": 50,
    }
    exact = [r for r in _call({"itmsNm": name, **window}, key) if r["itmsNm"] == name]
    if not exact:
        similar = _call({"likeItmsNm": name, **window}, key)
        names = sorted({r["itmsNm"] for r in similar})[:5]
        hint = f" 비슷한 이름: {', '.join(names)}" if names else ""
        raise StockNotFound(f"'{name}' 종목을 찾지 못했어요.{hint}")
    pick = sorted(exact, key=lambda r: r["basDt"], reverse=True)[0]
    return {
        "name": pick["itmsNm"],
        "code": pick["srtnCd"],
        "isin": pick["isinCd"],
        "market": pick.get("mrktCtg", ""),
    }


def fetch_history(stock: dict, key: str, days: int = 400) -> list[dict]:
    """최근 약 1년 반 분량의 일별 시세를 가져와요."""
    today = date.today()
    items = _call(
        {
            "isinCd": stock["isin"],
            "beginBasDt": _yyyymmdd(today - timedelta(days=days)),
            "endBasDt": _yyyymmdd(today + timedelta(days=1)),  # endBasDt는 '미만'
            "numOfRows": 1000,
        },
        key,
    )
    rows = sorted((_normalize(i) for i in items), key=lambda r: r["date"])
    if not rows:
        raise DataSourceError(f"{stock['name']}의 시세 데이터가 비어 있어요.")
    return rows


# ---------------------------------------------------------------- 데모 데이터
def demo_stock(name: str, index: int) -> dict:
    return {"name": name, "code": f"demo{index + 1}", "isin": "", "market": "DEMO"}


def demo_history(name: str, days: int = 400) -> list[dict]:
    """종목명으로 항상 같은 모양이 나오는 가짜 시세 (연습용)."""
    rng = random.Random(zlib.crc32(name.encode("utf-8")))
    drift = rng.uniform(-0.0006, 0.0010)
    price = rng.uniform(30_000, 300_000)
    rows: list[dict] = []
    day = date.today() - timedelta(days=1)
    while day.weekday() >= 5:
        day -= timedelta(days=1)
    dates = []
    while len(dates) < int(days * 0.68):
        if day.weekday() < 5:
            dates.append(day)
        day -= timedelta(days=1)
    for d in reversed(dates):
        change = rng.gauss(drift, 0.017)
        o = price
        price = max(1000.0, price * (1 + change))
        rows.append(
            {
                "date": d.isoformat(),
                "open": round(o, -1),
                "high": round(max(o, price) * 1.006, -1),
                "low": round(min(o, price) * 0.994, -1),
                "close": round(price, -1),
                "volume": float(int(rng.uniform(0.6, 1.6) * 5_000_000)),
            }
        )
    return rows
