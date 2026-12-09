import pandas as pd
import pytest

from screener.screen import ScreenParams, apply_screen


@pytest.fixture
def quotes():
    return pd.DataFrame([
        {"代码": "600519", "名称": "贵州茅台", "市场": "上海", "板块": "主板", "最新价": 1500.0,
         "涨跌幅": -2.0, "换手率(%)": 0.3, "成交额(亿元)": 61.0, "总市值(亿)": 18776.0,
         "PE(TTM)": 22.9, "市净率": 6.9, "停牌": False, "ST": False},
        {"代码": "000001", "名称": "平安银行", "市场": "深圳", "板块": "主板", "最新价": 12.2,
         "涨跌幅": 0.1, "换手率(%)": 0.5, "成交额(亿元)": 17.2, "总市值(亿)": 2365.0,
         "PE(TTM)": 4.5, "市净率": 0.5, "停牌": False, "ST": False},
        {"代码": "688001", "名称": "华兴源创", "市场": "上海", "板块": "科创板", "最新价": 30.0,
         "涨跌幅": 5.2, "换手率(%)": 8.0, "成交额(亿元)": 9.0, "总市值(亿)": 130.0,
         "PE(TTM)": 60.0, "市净率": 4.0, "停牌": False, "ST": False},
        {"代码": "300750", "名称": "宁德时代", "市场": "深圳", "板块": "创业板", "最新价": 200.0,
         "涨跌幅": 3.0, "换手率(%)": 2.0, "成交额(亿元)": 80.0, "总市值(亿)": 4600.0,
         "PE(TTM)": 25.0, "市净率": 6.0, "停牌": False, "ST": False},
        {"代码": "830799", "名称": "某ST股", "市场": "北京", "板块": "北交所", "最新价": 5.0,
         "涨跌幅": 1.0, "换手率(%)": 1.0, "成交额(亿元)": 0.5, "总市值(亿)": 20.0,
         "PE(TTM)": -10.0, "市净率": 1.0, "停牌": False, "ST": True},
        {"代码": "600000", "名称": "浦发银行", "市场": "上海", "板块": "主板", "最新价": 7.0,
         "涨跌幅": 0.0, "换手率(%)": 0.2, "成交额(亿元)": 5.0, "总市值(亿)": 2000.0,
         "PE(TTM)": 4.0, "市净率": 0.4, "停牌": True, "ST": False},
    ])


def test_default_excludes_st_and_suspended(quotes):
    out = apply_screen(quotes, ScreenParams())
    assert set(out["名称"]) == {"贵州茅台", "平安银行", "华兴源创", "宁德时代"}


def test_market_filter(quotes):
    out = apply_screen(quotes, ScreenParams(markets=["深圳"]))
    assert set(out["市场"]) == {"深圳"}


def test_board_filter(quotes):
    out = apply_screen(quotes, ScreenParams(boards=["科创板"]))
    assert list(out["名称"]) == ["华兴源创"]


def test_keep_st_when_disabled(quotes):
    out = apply_screen(quotes, ScreenParams(exclude_st=False, exclude_suspended=False))
    assert "某ST股" in set(out["名称"])


def test_change_range(quotes):
    out = apply_screen(quotes, ScreenParams(change_range=(2.0, 10.0)))
    assert set(out["名称"]) == {"华兴源创", "宁德时代"}


def test_amount_min(quotes):
    out = apply_screen(quotes, ScreenParams(amount_min=50.0))
    assert set(out["名称"]) == {"贵州茅台", "宁德时代"}


def test_market_cap_range(quotes):
    out = apply_screen(quotes, ScreenParams(market_cap_range=(1000.0, 5000.0)))
    assert set(out["名称"]) == {"平安银行", "宁德时代"}


def test_pe_range_drops_nan(quotes):
    quotes.loc[quotes["名称"] == "华兴源创", "PE(TTM)"] = float("nan")
    out = apply_screen(quotes, ScreenParams(pe_range=(0.0, 30.0)))
    assert "华兴源创" not in set(out["名称"])
    assert set(out["名称"]) == {"贵州茅台", "平安银行", "宁德时代"}


def test_sort_and_top_n(quotes):
    out = apply_screen(quotes, ScreenParams(sort_by="涨跌幅", ascending=False, top_n=2))
    assert list(out["名称"]) == ["华兴源创", "宁德时代"]


def test_empty_result(quotes):
    out = apply_screen(quotes, ScreenParams(change_range=(50.0, 60.0)))
    assert out.empty
