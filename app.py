import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

st.set_page_config(
    page_title="Bitcoin AI Dashboard",
    page_icon="₿",
    layout="wide"
)

st.title("₿ Bitcoin AI Dashboard")
st.caption("BTC, DXY ve ABD 10Y verileriyle basit yön tahmini")

@st.cache_data(ttl=900)
def fix_columns(df):
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

@st.cache_data(ttl=900)
def get_data(ticker, period="3y"):
    df = yf.download(
        ticker,
        period=period,
        interval="1d",
        progress=False,
        auto_adjust=False
    )
    df = fix_columns(df)
    return df[["Open", "High", "Low", "Close", "Volume"]]

@st.cache_data(ttl=900)
def load_dataset():
    btc = get_data("BTC-USD", "3y")
    dxy = get_data("DX-Y.NYB", "3y")
    us10y = get_data("^TNX", "3y")

    df = pd.DataFrame(index=btc.index)
    df["BTC_Close"] = btc["Close"]
    df["BTC_Return"] = btc["Close"].pct_change()
    df["BTC_Volume"] = btc["Volume"]
    df["DXY_Close"] = dxy["Close"]
    df["DXY_Return"] = dxy["Close"].pct_change()
    df["US10Y_Close"] = us10y["Close"]
    df["US10Y_Return"] = us10y["Close"].pct_change()

    df["BTC_MA7"] = df["BTC_Close"].rolling(7).mean()
    df["BTC_MA30"] = df["BTC_Close"].rolling(30).mean()
    df["BTC_Volatility_7"] = df["BTC_Return"].rolling(7).std()
    df["BTC_Volatility_30"] = df["BTC_Return"].rolling(30).std()

    df["Target"] = (df["BTC_Close"].shift(-1) > df["BTC_Close"]).astype(int)

    df = df.dropna()
    return df

def train_model(df):
    features = [
        "BTC_Close",
        "BTC_Return",
        "BTC_Volume",
        "DXY_Close",
        "DXY_Return",
        "US10Y_Close",
        "US10Y_Return",
        "BTC_MA7",
        "BTC_MA30",
        "BTC_Volatility_7",
        "BTC_Volatility_30"
    ]

    X = df[features]
    y = df["Target"]

    split_index = int(len(df) * 0.8)

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]
    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=5,
        random_state=42,
        class_weight="balanced"
    )

    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    accuracy = accuracy_score(y_test, preds)

    latest_features = X.iloc[[-1]]
    probability_up = model.predict_proba(latest_features)[0][1]

    importance = pd.DataFrame({
        "Gösterge": features,
        "Önem": model.feature_importances_
    }).sort_values("Önem", ascending=False)

    return model, accuracy, probability_up, importance

df = load_dataset()
model, accuracy, probability_up, importance = train_model(df)

latest = df.iloc[-1]

col1, col2 = st.columns(2)
col3, col4 = st.columns(2)

col1.metric("BTC Fiyatı", f"${latest['BTC_Close']:,.0f}")
col2.metric("DXY", f"{latest['DXY_Close']:.2f}")
col3.metric("ABD 10Y", f"{latest['US10Y_Close']:.2f}")
col4.metric("Model Test Başarısı", f"%{accuracy * 100:.1f}")

st.subheader("AI Yön Tahmini")

if probability_up >= 0.60:
    st.success(f"Model yarın yükseliş olasılığını %{probability_up * 100:.1f} olarak hesaplıyor.")
elif probability_up <= 0.40:
    st.error(f"Model yarın düşüş riskini yüksek görüyor. Yükseliş olasılığı %{probability_up * 100:.1f}.")
else:
    st.warning(f"Model kararsız bölgede. Yükseliş olasılığı %{probability_up * 100:.1f}.")

st.caption("Bu tahmin yatırım tavsiyesi değildir. Eğitim ve analiz amaçlıdır.")

st.subheader("BTC Fiyat Grafiği")

fig = go.Figure()
fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["BTC_Close"],
        mode="lines",
        name="BTC"
    )
)

fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["BTC_MA7"],
        mode="lines",
        name="7 Günlük Ortalama"
    )
)

fig.add_trace(
    go.Scatter(
        x=df.index,
        y=df["BTC_MA30"],
        mode="lines",
        name="30 Günlük Ortalama"
    )
)

fig.update_layout(
    height=430,
    margin=dict(l=10, r=10, t=30, b=10),
    xaxis_title="Tarih",
    yaxis_title="USD"
)

st.plotly_chart(fig, use_container_width=True)

st.subheader("Modelin En Çok Baktığı Göstergeler")
st.dataframe(importance, use_container_width=True)

st.subheader("Son 10 Günlük Veri")
st.dataframe(df.tail(10), use_container_width=True)

st.subheader("Basit Yorum")

yorumlar = []

if latest["BTC_Close"] > latest["BTC_MA30"]:
    yorumlar.append("BTC 30 günlük ortalamanın üzerinde. Bu kısa vadede pozitif kabul edilebilir.")
else:
    yorumlar.append("BTC 30 günlük ortalamanın altında. Bu kısa vadede zayıflık göstergesi olabilir.")

if latest["DXY_Return"] > 0:
    yorumlar.append("DXY son gün yükselmiş. Bu Bitcoin için baskı oluşturabilir.")
else:
    yorumlar.append("DXY son gün düşmüş. Bu Bitcoin için daha rahat bir ortam oluşturabilir.")

if latest["US10Y_Return"] > 0:
    yorumlar.append("ABD 10 yıllık tahvil faizi yükselmiş. Riskli varlıklar için negatif olabilir.")
else:
    yorumlar.append("ABD 10 yıllık tahvil faizi gerilemiş. Riskli varlıklar için olumlu olabilir.")

for y in yorumlar:
    st.write("• " + y)
