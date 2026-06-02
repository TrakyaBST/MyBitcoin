import streamlit as st
import yfinance as yf
import pandas as pd
import requests
import plotly.graph_objects as go

st.set_page_config(
    page_title="Bitcoin Dashboard",
    page_icon="₿",
    layout="wide"
)

st.title("₿ Bitcoin Piyasa Paneli")
st.caption("BTC fiyatı, CME gap, destek-direnç, DXY, ABD 10Y ve on-chain veri")

@st.cache_data(ttl=900)
def fix_yfinance_columns(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

@st.cache_data(ttl=900)
def download_yf(ticker, period="90d"):
    df = yf.download(
        ticker,
        period=period,
        interval="1d",
        progress=False,
        auto_adjust=False
    )
    return fix_yfinance_columns(df)

@st.cache_data(ttl=900)
def get_market_data(period="90d"):
    btc_spot = download_yf("BTC-USD", period)
    btc_cme = download_yf("BTC=F", period)
    dxy = download_yf("DX-Y.NYB", period)
    us10y = download_yf("^TNX", period)
    return btc_spot, btc_cme, dxy, us10y

def latest_value(df, col="Close"):
    return float(df[col].dropna().iloc[-1])

def support_resistance(df, window=7):
    close = df["Close"].dropna()
    support = close.rolling(window).min().tail(20).min()
    resistance = close.rolling(window).max().tail(20).max()
    return float(support), float(resistance)

def detect_cme_gaps(cme_df, min_gap_pct=0.5):
    df = cme_df.copy()
    df["Prev_Close"] = df["Close"].shift(1)
    df["Gap"] = df["Open"] - df["Prev_Close"]
    df["Gap_%"] = (df["Gap"] / df["Prev_Close"]) * 100

    gaps = df[df["Gap_%"].abs() >= min_gap_pct][
        ["Open", "Prev_Close", "Gap", "Gap_%"]
    ]

    return gaps.tail(10)

@st.cache_data(ttl=1800)
def get_onchain_transactions():
    try:
        url = "https://api.blockchain.info/charts/n-transactions"
        params = {"timespan": "30days", "format": "json"}
        r = requests.get(url, params=params, timeout=20)
        data = r.json()["values"]

        df = pd.DataFrame(data)
        df["date"] = pd.to_datetime(df["x"], unit="s")
        df = df.rename(columns={"y": "transactions"})
        return df[["date", "transactions"]]
    except Exception:
        return pd.DataFrame()

period = st.sidebar.selectbox(
    "Veri aralığı",
    ["30d", "90d", "180d", "1y"],
    index=1
)

min_gap_pct = st.sidebar.slider(
    "CME gap minimum %",
    0.1,
    3.0,
    0.5,
    0.1
)

btc_spot, btc_cme, dxy, us10y = get_market_data(period)

latest_btc = latest_value(btc_spot)
latest_cme = latest_value(btc_cme)
latest_dxy = latest_value(dxy)
latest_us10y = latest_value(us10y)

support, resistance = support_resistance(btc_spot)
gaps = detect_cme_gaps(btc_cme, min_gap_pct)
onchain = get_onchain_transactions()

col1, col2 = st.columns(2)
col3, col4 = st.columns(2)

col1.metric("BTC Spot", f"${latest_btc:,.0f}")
col2.metric("CME BTC Futures", f"${latest_cme:,.0f}")
col3.metric("Yakın Destek", f"${support:,.0f}")
col4.metric("Yakın Direnç", f"${resistance:,.0f}")

col5, col6 = st.columns(2)
col5.metric("DXY", f"{latest_dxy:.2f}")
col6.metric("ABD 10Y Tahvil", f"{latest_us10y:.2f}")

st.subheader("BTC Fiyat Grafiği")

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=btc_spot.index,
        y=btc_spot["Close"],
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
    yaxis_title="Fiyat USD"
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("CME Gap Tablosu")
st.dataframe(gaps, use_container_width=True)

st.subheader("On-Chain: Günlük İşlem Sayısı")
if not onchain.empty:
    st.line_chart(onchain.set_index("date")["transactions"])
else:
    st.warning("On-chain veri alınamadı.")

st.subheader("Genel Yorum")

dxy_avg = float(dxy["Close"].tail(30).mean())

yorumlar = []

if latest_btc <= support * 1.02:
    yorumlar.append("BTC destek bölgesine yakın. Destek kırılırsa satış baskısı artabilir.")
elif latest_btc >= resistance * 0.98:
    yorumlar.append("BTC direnç bölgesine yakın. Direnç kırılırsa momentum artabilir.")
else:
    yorumlar.append("BTC destek ve direnç arasında. Net yön için ek teyit gerekir.")

if latest_dxy > dxy_avg:
    yorumlar.append("DXY 30 günlük ortalamanın üzerinde. Bu, riskli varlıklar için baskı oluşturabilir.")
else:
    yorumlar.append("DXY 30 günlük ortalamanın altında. Bu, Bitcoin için daha olumlu olabilir.")

for y in yorumlar:
    st.write("• " + y)

st.caption("Not: Bu panel yatırım tavsiyesi değildir; eğitim ve takip amaçlıdır.")
