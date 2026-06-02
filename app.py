import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(
    page_title="Bitcoin Dashboard",
    page_icon="₿",
    layout="wide"
)

st.title("₿ Bitcoin Piyasa Paneli")
st.caption("BTC fiyatı, CME gap, destek-direnç, DXY ve ABD 10 yıllık tahvil faizi")

@st.cache_data(ttl=900)
def fix_columns(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

@st.cache_data(ttl=900)
def get_data(ticker, period="90d"):
    df = yf.download(
        ticker,
        period=period,
        interval="1d",
        progress=False,
        auto_adjust=False
    )
    return fix_columns(df)

def latest(df):
    return float(df["Close"].dropna().iloc[-1])

def support_resistance(df, window=7):
    close = df["Close"].dropna()
    support = close.rolling(window).min().tail(20).min()
    resistance = close.rolling(window).max().tail(20).max()
    return float(support), float(resistance)

def detect_cme_gaps(df, min_gap_pct=0.5):
    cme = df.copy()
    cme["Prev_Close"] = cme["Close"].shift(1)
    cme["Gap"] = cme["Open"] - cme["Prev_Close"]
    cme["Gap_%"] = (cme["Gap"] / cme["Prev_Close"]) * 100

    gaps = cme[cme["Gap_%"].abs() >= min_gap_pct][
        ["Open", "Prev_Close", "Gap", "Gap_%"]
    ]

    return gaps.tail(10)

period = st.sidebar.selectbox(
    "Veri aralığı",
    ["30d", "90d", "180d", "1y"],
    index=1
)

min_gap_pct = st.sidebar.slider(
    "CME Gap minimum %",
    0.1,
    3.0,
    0.5,
    0.1
)

btc = get_data("BTC-USD", period)
cme = get_data("BTC=F", period)
dxy = get_data("DX-Y.NYB", period)
us10y = get_data("^TNX", period)

btc_price = latest(btc)
cme_price = latest(cme)
dxy_value = latest(dxy)
us10y_value = latest(us10y)

support, resistance = support_resistance(btc)
gaps = detect_cme_gaps(cme, min_gap_pct)

col1, col2 = st.columns(2)
col3, col4 = st.columns(2)
col5, col6 = st.columns(2)

col1.metric("BTC Spot", f"${btc_price:,.0f}")
col2.metric("CME BTC Futures", f"${cme_price:,.0f}")
col3.metric("Yakın Destek", f"${support:,.0f}")
col4.metric("Yakın Direnç", f"${resistance:,.0f}")
col5.metric("DXY", f"{dxy_value:.2f}")
col6.metric("ABD 10Y Tahvil", f"{us10y_value:.2f}")

st.subheader("BTC Fiyat Grafiği")

fig = go.Figure()

fig.add_trace(
    go.Scatter(
        x=btc.index,
        y=btc["Close"],
        mode="lines",
        name="BTC Spot"
    )
)

fig.add_hline(y=support, line_dash="dash", annotation_text="Destek")
fig.add_hline(y=resistance, line_dash="dash", annotation_text="Direnç")

fig.update_layout(
    height=420,
    margin=dict(l=10, r=10, t=30, b=10),
    xaxis_title="Tarih",
    yaxis_title="USD"
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Son CME Gapler")
st.dataframe(gaps, use_container_width=True)

st.subheader("Genel Yorum")

dxy_avg = float(dxy["Close"].tail(30).mean())

if btc_price <= support * 1.02:
    st.warning("BTC destek bölgesine yakın. Destek kırılırsa satış baskısı artabilir.")
elif btc_price >= resistance * 0.98:
    st.success("BTC direnç bölgesine yakın. Direnç kırılırsa momentum artabilir.")
else:
    st.info("BTC destek ve direnç arasında. Net yön için ek teyit gerekir.")

if dxy_value > dxy_avg:
    st.warning("DXY son 30 günlük ortalamanın üzerinde. Bu, riskli varlıklar için baskı oluşturabilir.")
else:
    st.success("DXY son 30 günlük ortalamanın altında. Bu, Bitcoin için daha olumlu olabilir.")

st.caption("Bu panel yatırım tavsiyesi değildir; eğitim ve takip amaçlıdır.")
