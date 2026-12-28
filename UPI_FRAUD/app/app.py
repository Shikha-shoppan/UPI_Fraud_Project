import pickle

import pandas as pd
import pymysql
import streamlit as st

st.set_page_config(page_title="UPI Shield", page_icon="🛡️", layout="centered")

# Numeric columns that were scaled during training
DEFAULT_NUM_COLS = [
    "transaction_hour",
    "transaction_amount",
    "account_balance",
    "credit_score",
    "emi_amount",
]
CAT_COLS = ["merchant_category", "channel", "account_type"]

# ------------------------------------------------------------------
# Styling
# ------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp { font-family: 'Inter', 'Segoe UI', sans-serif; }
.stApp { background: #fcfcfc; }
#MainMenu, footer, header { visibility: hidden; }
.block-container { max-width: 980px; padding-top: 1.5rem; padding-bottom: 3rem; }

.hero { background: #102d4f; border-radius: 18px; padding: 22px 24px 24px 24px;
        color: #fff; margin-bottom: 14px; }
.hero-top { display: flex; align-items: center; justify-content: space-between; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand svg { width: 28px; height: 28px; }
.brand-name { font-size: 1.35rem; font-weight: 600; line-height: 1.1; }
.brand-sub { font-size: .82rem; color: #a9c4e4; }
.pill { background: rgba(34,197,94,.18); color: #22c55e; font-weight: 600;
        font-size: .85rem; padding: 4px 12px; border-radius: 999px; }
.hero h1 { color: #fff; font-size: 1.75rem; font-weight: 700; margin: 22px 0 6px 0; padding: 0; }
.hero p { color: #bcd2ec; margin: 0; font-size: 1rem; }

[data-testid="stVerticalBlockBorderWrapper"] {
    border: 1px solid #e5e7eb !important; border-radius: 18px !important;
    background: #fdfdfd; padding: 6px 8px;
}
.card-title { font-size: 1.1rem; font-weight: 600; color: #111827; margin: 4px 0 2px 0; }

[data-testid="stWidgetLabel"] p { font-size: .85rem; color: #4b5563; }
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="base-input"] {
    background: transparent !important; border-color: transparent !important; font-size: 1.05rem;
}
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
    border-color: #1d4ed8 !important;
}
.stNumberInput button { display: none; }

.slider-head { display: flex; justify-content: space-between; align-items: baseline; margin-top: 6px; }
.slider-label { font-size: .85rem; color: #4b5563; font-weight: 500; }
.slider-value { font-size: 1.7rem; font-weight: 700; color: #102d4f; }
[data-testid="stSlider"] { padding: 0 10px; }
[data-testid="stSliderThumbValue"] { display: none; }
[data-testid="stSlider"] [data-baseweb="slider"] { filter: hue-rotate(205deg); }
[data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {
    font-size: .75rem; color: #6b7280;
}

.stButton > button { width: 100%; background: #1d4ed8; color: #fff; border: none;
    border-radius: 16px; height: 3.4rem; font-size: 1.05rem; font-weight: 700; letter-spacing: .02em; }
.stButton > button:hover { background: #1e40af; color: #fff; border: none; }
.stButton > button:focus-visible { outline: 3px solid #93c5fd; outline-offset: 2px; }

.result { border: 1px solid #e5e7eb; border-radius: 18px; background: #fdfdfd;
          padding: 26px 16px; text-align: center; margin-top: 14px; }
.result h3 { margin: 12px 0 4px 0; font-size: 1.15rem; font-weight: 600; color: #111827; }
.result p { margin: 0; color: #6b7280; font-size: .9rem; }
.result.fraud { background: #fef2f2; border-color: #fecaca; }
.result.fraud h3 { color: #b91c1c; }
.result.safe { background: #f0fdf4; border-color: #bbf7d0; }
.result.safe h3 { color: #15803d; }
.art { width: 250px; height: 140px; border-radius: 16px; background: #cfe0fb;
       margin: 0 auto; display: flex; align-items: center; justify-content: center; }
.art svg { width: 110px; height: 110px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

SHIELD_SMALL = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="#7dc4f5" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l7 3v5c0 4.5-3 8.2-7 9.5C8 19.2 5 15.5 5 11V6l7-3z"/>'
    '<path d="M9 12l2 2 4-4"/></svg>'
)
SHIELD_BIG = (
    '<svg viewBox="0 0 120 120"><rect x="28" y="12" width="52" height="86" rx="9" '
    'fill="#fff" stroke="#8fb0ea" stroke-width="3"/>'
    '<path d="M72 44l22 8v16c0 14-9 24-22 29-13-5-22-15-22-29V52l22-8z" fill="#3b82f6"/>'
    '<path d="M62 70l7 7 13-14" fill="none" stroke="#fff" stroke-width="6" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="22" cy="40" r="7" fill="#d4a24c"/><circle cx="98" cy="86" r="7" fill="#d4a24c"/></svg>'
)
ALERT_ICON = (
    '<svg viewBox="0 0 24 24" width="56" height="56" fill="none" stroke="#dc2626" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l7 3v5c0 4.5-3 8.2-7 9.5C8 19.2 5 15.5 5 11V6l7-3z"/>'
    '<path d="M12 8v4M12 15.5v.01"/></svg>'
)
OK_ICON = (
    '<svg viewBox="0 0 24 24" width="56" height="56" fill="none" stroke="#16a34a" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l7 3v5c0 4.5-3 8.2-7 9.5C8 19.2 5 15.5 5 11V6l7-3z"/>'
    '<path d="M9 12l2 2 4-4"/></svg>'
)


# ------------------------------------------------------------------
# Model loading
# ------------------------------------------------------------------
@st.cache_resource
def load_artifacts():
    def _load(name):
        with open(name, "rb") as f:
            return pickle.load(f)

    return {
        "model": _load("upi_estimate.sav"),
        "scaler": _load("scaler.sav"),
        "encoded": _load("encoded_data.sav"),
        "direction_map": _load("direction_mapping.sav"),
        "category_values": _load("category_values.sav"),
    }


def model_columns(art):
    """Feature columns in the exact order the model was trained on."""
    model = art["model"]
    if hasattr(model, "feature_names_in_"):
        return list(model.feature_names_in_)
    return list(art["encoded"].drop(columns=["is_fraud"]).columns)


def scaler_columns(art):
    """Numeric columns in the exact order the scaler was fitted on."""
    scaler = art["scaler"]
    if hasattr(scaler, "feature_names_in_"):
        return list(scaler.feature_names_in_)
    return DEFAULT_NUM_COLS


def encode_direction(value, mapping):
    if value in mapping:
        return mapping[value]
    lowered = {str(k).lower(): v for k, v in mapping.items()}
    return lowered[str(value).lower()]


def build_features(raw, art):
    """Turn the form values into the one row the model expects."""
    cols = model_columns(art)
    row = pd.Series(0.0, index=cols)

    # plain numeric / binary columns
    for name in ["transaction_amount", "account_balance", "credit_score",
                 "has_loan", "emi_amount", "transaction_hour"]:
        if name in row.index:
            row[name] = raw[name]

    if "transaction_direction" in row.index:
        row["transaction_direction"] = encode_direction(
            raw["transaction_direction"], art["direction_map"]
        )

    # one-hot columns: set the matching dummy to 1 (the dropped category stays 0)
    for col in CAT_COLS:
        dummy = f"{col}_{raw[col]}"
        if dummy in row.index:
            row[dummy] = 1.0

    X = pd.DataFrame([row.values], columns=cols)

    # scale the numeric columns with the scaler's own column order
    num_cols = scaler_columns(art)
    X[num_cols] = art["scaler"].transform(X[num_cols])
    return X


def predict(raw, art, threshold):
    X = build_features(raw, art)
    model = art["model"]
    classes = list(model.classes_)
    proba = model.predict_proba(X)[0]
    fraud_p = float(proba[classes.index(1)])
    is_fraud = int(fraud_p >= threshold)
    return is_fraud, fraud_p, X


def save_to_db(values):
    conn = pymysql.connect(host="localhost", user="root", password="1234", database="UPIFRAUD")
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO upi_transactions (
                    transaction_amount, transaction_direction, account_balance,
                    credit_score, has_loan, emi_amount, transaction_hour,
                    merchant_category, channel, account_type, is_fraud
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                values,
            )
        conn.commit()
    finally:
        conn.close()


# ------------------------------------------------------------------
# Page
# ------------------------------------------------------------------
def main():
    art = load_artifacts()
    cats = art["category_values"]

    st.markdown(
        f"""
        <div class="hero">
            <div class="hero-top">
                <div class="brand">{SHIELD_SMALL}
                    <div><div class="brand-name">UPI Shield</div>
                    <div class="brand-sub">AI-Powered Fraud Detection</div></div>
                </div>
                <span class="pill">Active</span>
            </div>
            <h1>Secure Your Transactions</h1>
            <p>Analyze UPI payments and identify potentially fraudulent activities.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns(2, gap="small")

    with left:
        with st.container(border=True):
            st.markdown('<div class="card-title">Transaction details</div>', unsafe_allow_html=True)
            transaction_amount = st.number_input("Amount (₹)", min_value=0.0, value=0.0, format="%.2f")
            transaction_direction = st.selectbox("Direction", ["Credit", "Debit"])
            account_balance = st.number_input("Account balance (₹)", min_value=0.0, value=0.0, format="%.2f")

            score_header = st.empty()
            credit_score = st.slider("Credit score", 300, 900, 650, 1, label_visibility="collapsed")
            score_header.markdown(
                f"""<div class="slider-head"><span class="slider-label">Credit score</span>
                <span class="slider-value">{credit_score}</span></div>""",
                unsafe_allow_html=True,
            )

    with right:
        with st.container(border=True):
            st.markdown('<div class="card-title">Payment details</div>', unsafe_allow_html=True)
            merchant_category = st.selectbox("Merchant", cats["merchant_category"])
            channel = st.selectbox("Channel", cats["channel"])
            account_type = st.selectbox("Account type", cats["account_type"])
            transaction_hour = st.selectbox("Transaction hour", range(24), format_func=lambda h: f"{h:02d}")

    with st.container(border=True):
        st.markdown('<div class="card-title">Loan details</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        with c1:
            has_loan = st.selectbox("Has loan", [0, 1])
        with c2:
            emi_amount = st.number_input("EMI amount (₹)", min_value=0.0, value=0.0, format="%.2f")

    with st.container(border=True):
        st.markdown('<div class="card-title">Fraud threshold</div>', unsafe_allow_html=True)
        threshold = st.slider(
            "Flag a transaction as fraud when its fraud probability is at least this value",
            0.05, 0.95, 0.50, 0.05,
        )

    st.write("")
    clicked = st.button("🛡️  PREDICT FRAUD")

    if not clicked:
        st.markdown(
            f"""
            <div class="result">
                <div class="art">{SHIELD_BIG}</div>
                <h3>Waiting for transaction analysis</h3>
                <p>Your prediction result will appear here after submitting the transaction.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    raw = {
        "transaction_amount": transaction_amount,
        "transaction_direction": transaction_direction,
        "account_balance": account_balance,
        "credit_score": credit_score,
        "has_loan": has_loan,
        "emi_amount": emi_amount,
        "transaction_hour": transaction_hour,
        "merchant_category": merchant_category,
        "channel": channel,
        "account_type": account_type,
    }

    try:
        is_fraud, fraud_p, X_final = predict(raw, art, threshold)
    except Exception as e:
        st.error(f"Prediction failed: {e}")
        return

    if is_fraud:
        st.markdown(
            f'<div class="result fraud">{ALERT_ICON}<h3>Fraudulent transaction detected</h3></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f'<div class="result safe">{OK_ICON}<h3>Legitimate transaction</h3></div>',
            unsafe_allow_html=True,
        )

    with st.expander("Model details"):
        st.write(f"Fraud probability: **{fraud_p:.1%}**  |  Legitimate probability: **{1 - fraud_p:.1%}**")
        st.write(f"Threshold used: {threshold:.2f}")
        st.write("Features sent to the model (after scaling):")
        st.dataframe(X_final.T)

    try:
        save_to_db(
            (
                transaction_amount, transaction_direction, account_balance,
                credit_score, has_loan, emi_amount, transaction_hour,
                merchant_category, channel, account_type, is_fraud,
            )
        )
        st.toast("Transaction saved to the database.", icon="✅")
    except Exception as e:
        st.warning(f"Prediction done, but saving to the database failed: {e}")


if __name__ == "__main__":
    main()