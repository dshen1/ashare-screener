from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import akshare as ak
import pandas as pd

BEIJING = ZoneInfo("Asia/Shanghai")

PREFIX_TO_MARKET = {"sh": "上海", "sz": "深圳", "bj": "北京"}

STOCK_TYPE_TO_BOARD = {
    "GP-A-KCB": "科创板",
    "GP-A-CYB": "创业板",
    "GP-A": "主板",
    "GP": "北交所",
}


def _empty_quote_frame() -> pd.DataFrame:
    cols = [
        "代码", "名称", "市场", "板块", "最新价", "涨跌额", "涨跌幅",
        "成交量(万手)", "成交额(亿元)", "换手率(%)", "量比",
        "流通市值(亿)", "总市值(亿)", "PE(TTM)", "市净率", "涨速(%)",
        "5日涨跌幅(%)", "10日涨跌幅(%)", "20日涨跌幅(%)", "60日涨跌幅(%)",
        "52周涨跌幅(%)", "年初至今涨跌幅(%)", "主力净流入(万元)", "停牌", "ST",
    ]
    return pd.DataFrame(columns=cols)


def _normalize_tx(tx: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame()
    df["代码"] = tx["code"].str[-6:]
    df["名称"] = tx["name"].astype(str)
    df["市场"] = tx["code"].str[:2].map(PREFIX_TO_MARKET).fillna("其他")
    df["板块"] = tx["stock_type"].map(STOCK_TYPE_TO_BOARD).fillna(tx["stock_type"])
    numeric_cols = {
        "最新价": "zxj", "涨跌额": "zd", "涨跌幅": "zdf", "换手率(%)": "hsl",
        "量比": "lb", "流通市值(亿)": "ltsz", "总市值(亿)": "zsz",
        "PE(TTM)": "pe_ttm", "市净率": "pn", "涨速(%)": "speed",
        "5日涨跌幅(%)": "zdf_d5", "10日涨跌幅(%)": "zdf_d10",
        "20日涨跌幅(%)": "zdf_d20", "60日涨跌幅(%)": "zdf_d60",
        "52周涨跌幅(%)": "zdf_w52", "年初至今涨跌幅(%)": "zdf_y",
        "主力净流入(万元)": "zljlr",
    }
    for dst, src in numeric_cols.items():
        df[dst] = pd.to_numeric(tx[src], errors="coerce")
    df["成交量(万手)"] = pd.to_numeric(tx["volume"], errors="coerce") / 10000
    df["成交额(亿元)"] = pd.to_numeric(tx["turnover"], errors="coerce") / 10000
    df["停牌"] = tx["state"].astype(str).eq("S")
    df["ST"] = df["名称"].str.contains(r"\*?ST", regex=True)
    return df


def _normalize_sina(sina: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame()
    df["代码"] = sina["代码"].str[-6:]
    df["名称"] = sina["名称"].astype(str)
    df["市场"] = sina["代码"].str[:2].map(PREFIX_TO_MARKET).fillna("其他")
    df["板块"] = "未知"
    df["最新价"] = pd.to_numeric(sina["最新价"], errors="coerce")
    df["涨跌额"] = pd.to_numeric(sina["涨跌额"], errors="coerce")
    df["涨跌幅"] = pd.to_numeric(sina["涨跌幅"], errors="coerce")
    df["成交量(万手)"] = pd.to_numeric(sina["成交量"], errors="coerce") / 10000
    df["成交额(亿元)"] = pd.to_numeric(sina["成交额"], errors="coerce") / 1e8
    for col in ["换手率(%)", "量比", "流通市值(亿)", "总市值(亿)", "PE(TTM)",
                "市净率", "涨速(%)", "5日涨跌幅(%)", "10日涨跌幅(%)",
                "20日涨跌幅(%)", "60日涨跌幅(%)", "52周涨跌幅(%)",
                "年初至今涨跌幅(%)", "主力净流入(万元)"]:
        df[col] = pd.NA
    df["停牌"] = False
    df["ST"] = df["名称"].str.contains(r"\*?ST", regex=True)
    return df


def load_spot_quotes() -> tuple[pd.DataFrame, dict]:
    """Fetch realtime quotes for all A-shares.

    Returns (df, meta) where meta carries the data source and fetch time.
    Falls back to the Sina quote feed when the Tencent feed is unavailable.
    """
    fetched_at = datetime.now(BEIJING)
    try:
        tx = ak.stock_zh_a_spot_tx()
        if tx is None or len(tx) == 0:
            raise ValueError("tencent feed returned no rows")
        df = _normalize_tx(tx)
        source = "腾讯行情"
    except Exception:
        sina = ak.stock_zh_a_spot_sina()
        if sina is None or len(sina) == 0:
            raise ValueError("all quote feeds failed")
        df = _normalize_sina(sina)
        source = "新浪行情(备用, 不含估值/市值字段)"
    df = df.reset_index(drop=True)
    meta = {"source": source, "fetched_at": fetched_at, "count": len(df)}
    return df, meta


def load_stock_history(code: str, days: int = 120) -> pd.DataFrame:
    """Daily bars for one stock. `code` is the 6-digit code, e.g. '600519'."""
    prefix = {"6": "sh", "5": "sh", "9": "sh", "4": "bj", "8": "bj"}.get(code[0], "sz")
    symbol = f"{prefix}{code}"
    end = datetime.now(BEIJING)
    start = end - timedelta(days=int(days * 1.8))
    hist = ak.stock_zh_a_hist_tx(
        symbol=symbol,
        start_date=start.strftime("%Y%m%d"),
        end_date=end.strftime("%Y%m%d"),
        adjust="qfq",
    )
    hist = hist.tail(days).reset_index(drop=True)
    hist["date"] = pd.to_datetime(hist["date"])
    for col in ["open", "close", "high", "low", "volume", "amount"]:
        hist[col] = pd.to_numeric(hist[col], errors="coerce")
    return hist
