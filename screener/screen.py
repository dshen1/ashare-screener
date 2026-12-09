from dataclasses import dataclass, field

import pandas as pd

SORTABLE_COLUMNS = [
    "最新价", "涨跌幅", "涨跌额", "成交额(亿元)", "成交量(万手)",
    "换手率(%)", "量比", "总市值(亿)", "流通市值(亿)", "PE(TTM)",
    "市净率", "5日涨跌幅(%)", "20日涨跌幅(%)", "60日涨跌幅(%)",
    "52周涨跌幅(%)", "年初至今涨跌幅(%)", "主力净流入(万元)",
]


@dataclass
class ScreenParams:
    markets: list[str] = field(default_factory=lambda: ["上海", "深圳", "北京"])
    boards: list[str] = field(default_factory=lambda: ["主板", "创业板", "科创板", "北交所"])
    exclude_st: bool = True
    exclude_suspended: bool = True
    price_range: tuple[float, float] | None = None
    change_range: tuple[float, float] | None = None
    turnover_range: tuple[float, float] | None = None
    amount_min: float | None = None
    market_cap_range: tuple[float, float] | None = None
    pe_range: tuple[float, float] | None = None
    pb_range: tuple[float, float] | None = None
    sort_by: str = "成交额(亿元)"
    ascending: bool = False
    top_n: int | None = None


def _apply_range(df: pd.DataFrame, column: str, rng: tuple[float, float] | None) -> pd.DataFrame:
    if rng is None:
        return df
    low, high = rng
    return df[df[column].between(low, high, inclusive="both")]


def apply_screen(df: pd.DataFrame, params: ScreenParams) -> pd.DataFrame:
    out = df.copy()
    if params.markets:
        out = out[out["市场"].isin(params.markets)]
    if params.boards:
        out = out[out["板块"].isin(params.boards)]
    if params.exclude_st:
        out = out[~out["ST"]]
    if params.exclude_suspended:
        out = out[~out["停牌"]]
    out = _apply_range(out, "最新价", params.price_range)
    out = _apply_range(out, "涨跌幅", params.change_range)
    out = _apply_range(out, "换手率(%)", params.turnover_range)
    if params.amount_min is not None:
        out = out[out["成交额(亿元)"] >= params.amount_min]
    out = _apply_range(out, "总市值(亿)", params.market_cap_range)
    out = _apply_range(out, "PE(TTM)", params.pe_range)
    out = _apply_range(out, "市净率", params.pb_range)
    sort_col = params.sort_by if params.sort_by in out.columns else "成交额(亿元)"
    out = out.sort_values(sort_col, ascending=params.ascending, na_position="last")
    if params.top_n is not None and params.top_n > 0:
        out = out.head(params.top_n)
    return out.reset_index(drop=True)
