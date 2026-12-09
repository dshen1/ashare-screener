import pandas as pd
import streamlit as st
from pandas.io.formats.style import Styler

from screener import SORTABLE_COLUMNS, ScreenParams, apply_screen, load_spot_quotes, load_stock_history

st.set_page_config(page_title="A股市场筛选器", page_icon="📈", layout="wide")

DISPLAY_COLUMNS = [
    "代码", "名称", "市场", "板块", "最新价", "涨跌额", "涨跌幅",
    "成交量(万手)", "成交额(亿元)", "换手率(%)", "量比",
    "总市值(亿)", "流通市值(亿)", "PE(TTM)", "市净率",
    "5日涨跌幅(%)", "20日涨跌幅(%)", "60日涨跌幅(%)", "52周涨跌幅(%)",
    "年初至今涨跌幅(%)", "主力净流入(万元)",
]

CHANGE_COLUMNS = ["涨跌幅", "涨速(%)", "5日涨跌幅(%)", "10日涨跌幅(%)", "20日涨跌幅(%)",
                  "60日涨跌幅(%)", "52周涨跌幅(%)", "年初至今涨跌幅(%)"]


@st.cache_data(ttl=120, show_spinner="正在获取全市场实时行情…")
def _quotes():
    return load_spot_quotes()


@st.cache_data(ttl=600, show_spinner="正在获取历史行情…")
def _history(code: str, days: int):
    return load_stock_history(code, days)


def _slider(df: pd.DataFrame, column: str, label: str, fmt: str = "%.2f"):
    values = pd.to_numeric(df[column], errors="coerce").dropna()
    if values.empty:
        return None
    low, high = float(values.min()), float(values.max())
    if low == high:
        low, high = low - 1.0, high + 1.0
    return st.slider(label, low, high, (low, high), format=fmt, key=f"slider_{column}")


def _style_result(df: pd.DataFrame) -> Styler:
    fmt = {col: "{:.2f}" for col in DISPLAY_COLUMNS if col not in ("代码", "名称", "市场", "板块")}
    fmt["主力净流入(万元)"] = "{:,.0f}"
    fmt["成交量(万手)"] = "{:,.1f}"
    styler = df[DISPLAY_COLUMNS].style.format(fmt, na_rep="-")

    def _color_change(val):
        try:
            v = float(val)
        except (TypeError, ValueError):
            return ""
        if v > 0:
            return "color: #d62728; font-weight: bold"
        if v < 0:
            return "color: #2ca02c; font-weight: bold"
        return ""

    for col in CHANGE_COLUMNS:
        if col in DISPLAY_COLUMNS:
            styler = styler.map(_color_change, subset=[col])
    return styler


def main():
    st.title("📈 A股市场筛选器")
    st.caption("数据来源: 腾讯/新浪行情(经 akshare), 红涨绿跌为 A 股惯例")

    try:
        df, meta = _quotes()
    except Exception as exc:
        st.error(f"行情获取失败: {exc}")
        st.stop()

    with st.sidebar:
        st.header("数据")
        st.caption(f"来源: {meta['source']}")
        st.caption(f"获取时间: {meta['fetched_at']:%Y-%m-%d %H:%M:%S} (北京时间), 共 {meta['count']} 只股票")
        if st.button("🔄 刷新行情", width="stretch"):
            st.cache_data.clear()
            st.rerun()

        st.header("筛选条件")
        markets = st.multiselect("交易所", ["上海", "深圳", "北京"], default=["上海", "深圳", "北京"])
        boards = st.multiselect("板块", ["主板", "创业板", "科创板", "北交所"],
                                default=["主板", "创业板", "科创板", "北交所"])
        exclude_st = st.checkbox("排除 ST/*ST", value=True)
        exclude_suspended = st.checkbox("排除停牌", value=True)

        with st.expander("价格与涨跌", expanded=True):
            price_range = _slider(df, "最新价", "最新价区间(元)")
            change_range = _slider(df, "涨跌幅", "涨跌幅区间(%)")
            turnover_range = _slider(df, "换手率(%)", "换手率区间(%)")
            amount_min = st.number_input("成交额下限(亿元)", min_value=0.0, value=0.0, step=1.0)

        with st.expander("市值与估值", expanded=False):
            cap_range = _slider(df, "总市值(亿)", "总市值区间(亿元)", fmt="%.0f")
            pe_range = _slider(df, "PE(TTM)", "PE(TTM)区间")
            pb_range = _slider(df, "市净率", "市净率(PB)区间")

        with st.expander("排序与展示", expanded=True):
            sort_by = st.selectbox("排序字段", SORTABLE_COLUMNS, index=SORTABLE_COLUMNS.index("成交额(亿元)"))
            ascending = st.radio("排序方向", ["降序", "升序"], horizontal=True) == "升序"
            top_n = st.number_input("最多显示条数(0=全部)", min_value=0, value=200, step=50)

    params = ScreenParams(
        markets=markets, boards=boards,
        exclude_st=exclude_st, exclude_suspended=exclude_suspended,
        price_range=price_range, change_range=change_range,
        turnover_range=turnover_range, amount_min=amount_min if amount_min > 0 else None,
        market_cap_range=cap_range, pe_range=pe_range, pb_range=pb_range,
        sort_by=sort_by, ascending=ascending, top_n=top_n or None,
    )
    result = apply_screen(df, params)

    up = int((result["涨跌幅"] > 0).sum())
    down = int((result["涨跌幅"] < 0).sum())
    flat = int((result["涨跌幅"] == 0).sum())
    cols = st.columns(5)
    cols[0].metric("筛选结果", f"{len(result)} 只")
    cols[1].metric("上涨", f"{up} 只", delta=f"{up / len(result) * 100:.1f}%" if len(result) else None)
    cols[2].metric("下跌", f"{down} 只", delta=f"{down / len(result) * 100:.1f}%" if len(result) else None)
    cols[3].metric("平盘", f"{flat} 只")
    cols[4].metric("平均涨跌幅", f"{result['涨跌幅'].mean():.2f}%" if len(result) else "-")

    if result.empty:
        st.warning("没有符合条件的股票, 请放宽筛选条件。")
        return

    st.download_button(
        "⬇️ 下载筛选结果 CSV",
        result.to_csv(index=False).encode("utf-8-sig"),
        file_name="a_share_screen.csv",
        mime="text/csv",
    )
    st.dataframe(_style_result(result), width="stretch", hide_index=True)

    st.subheader("涨幅榜 / 跌幅榜(前 15)")
    top = pd.concat([result.nlargest(15, "涨跌幅"), result.nsmallest(15, "涨跌幅")]).drop_duplicates(subset="代码")
    st.bar_chart(top.set_index("名称")[["涨跌幅"]], y="涨跌幅")

    st.subheader("换手率 vs 涨跌幅(气泡大小=总市值)")
    scatter = result.dropna(subset=["换手率(%)", "涨跌幅", "总市值(亿)"])
    if not scatter.empty:
        st.scatter_chart(scatter, x="换手率(%)", y="涨跌幅", size="总市值(亿)", color="涨跌幅")

    st.divider()
    st.subheader("个股详情")
    options = {f"{row.名称} {row.代码}": row.代码 for row in result.itertuples()}
    label = st.selectbox("选择股票", list(options.keys()))
    code = options[label]
    try:
        hist = _history(code, 120)
        info = result[result["代码"] == code].iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("最新价", f"{info['最新价']:.2f}")
        c2.metric("涨跌幅", f"{info['涨跌幅']:.2f}%")
        c3.metric("PE(TTM)", f"{info['PE(TTM)']:.2f}" if pd.notna(info["PE(TTM)"]) else "-")
        c4.metric("总市值", f"{info['总市值(亿)']:.1f} 亿")
        st.line_chart(hist.set_index("date")[["close"]])
        st.bar_chart(hist.set_index("date")[["volume"]])
    except Exception as exc:
        st.warning(f"历史行情获取失败: {exc}")


if __name__ == "__main__":
    main()
