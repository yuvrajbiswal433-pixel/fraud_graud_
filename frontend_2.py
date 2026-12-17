from __future__ import annotations
import json
import math
import os
import random
import time
from datetime import datetime
from typing import Any

import plotly.graph_objects as go
import requests
import streamlit as st

# ==============================================================================
# 1. CONFIGURATION & EXACT 89-FEATURE CONTRACT
# ==============================================================================

DEFAULT_API_URL = (
    os.getenv("API_BASE_URL") or os.getenv("API_URL") or "http://127.0.0.1:8000"
).rstrip("/")
REQUEST_TIMEOUT_SECONDS = 12
CUSTOM_OPTION_LABEL = "Custom text…"

CATEGORICAL_SPECS: list[dict[str, Any]] = [
    {
        "name": "ProductCD",
        "label": "Product Code",
        "hint": "Service or product channel for the transaction",
        "options": ["W", "C", "R", "H", "S"],
        "default": "W",
    },
    {
        "name": "card4",
        "label": "Card Network",
        "hint": "Payment card network / brand",
        "options": ["visa", "mastercard", "american express", "discover"],
        "default": "visa",
    },
    {
        "name": "card6",
        "label": "Card Type",
        "hint": "Funding classification of the payment card",
        "options": ["debit", "credit", "debit or credit", "charge card"],
        "default": "debit",
    },
    {
        "name": "P_emaildomain",
        "label": "Purchaser Email Domain",
        "hint": "Email domain associated with the purchaser",
        "options": [
            "gmail.com",
            "yahoo.com",
            "hotmail.com",
            "anonymous.com",
            "aol.com",
            "comcast.net",
            "icloud.com",
            "outlook.com",
            "msn.com",
            "att.net",
            "Other",
        ],
        "default": "gmail.com",
    },
]

TRANSACTION_CARD_FEATURES = [
    "TransactionAmt",
    "TransactionDT",
    "card2",
    "card3",
    "card5",
    "addr1",
    "D1",
    "D15",
]

COUNT_FEATURES = [
    "C1",
    "C2",
    "C4",
    "C5",
    "C6",
    "C7",
    "C8",
    "C9",
    "C10",
    "C11",
    "C12",
    "C13",
    "C14",
]

VESTA_FEATURES = [
    "V12", "V17", "V18", "V20", "V22", "V30", "V32", "V33", "V34", "V53",
    "V54", "V61", "V62", "V70", "V75", "V84", "V87", "V90", "V91", "V92",
    "V94", "V95", "V96", "V97", "V98", "V99", "V100", "V101", "V102", "V103",
    "V123", "V124", "V126", "V127", "V132", "V133", "V134", "V135", "V279", "V280",
    "V281", "V282", "V283", "V285", "V287", "V288", "V289", "V290", "V291", "V292",
    "V293", "V294", "V295", "V296", "V298", "V299", "V306", "V308", "V310", "V312",
    "V314", "V315", "V317", "V318",
]

NUMERIC_SECTIONS: list[dict[str, Any]] = [
    {
        "id": "Transaction & Card Info",
        "subtitle": "Core payment amount, timestamp delta, card metadata, region, and time deltas",
        "features": TRANSACTION_CARD_FEATURES,
    },
    {
        "id": "Count Features (C1–C14)",
        "subtitle": "Entity association and velocity counting features",
        "features": COUNT_FEATURES,
    },
    {
        "id": "Vesta Features (V12–V318)",
        "subtitle": "64 Vesta engineered ranking, coincidence, and rolling amount signals",
        "features": VESTA_FEATURES,
    },
]

NUMERIC_FEATURES = TRANSACTION_CARD_FEATURES + COUNT_FEATURES + VESTA_FEATURES
CATEGORICAL_FEATURES = [spec["name"] for spec in CATEGORICAL_SPECS]
ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Sanity-check exact 89-feature contract at import time
assert len(NUMERIC_FEATURES) == 85, f"Expected 85 numeric features, got {len(NUMERIC_FEATURES)}"
assert len(CATEGORICAL_FEATURES) == 4, f"Expected 4 categorical features, got {len(CATEGORICAL_FEATURES)}"
assert len(set(ALL_FEATURES)) == 89, "Duplicate features found in ALL_FEATURES"

MONETARY_FEATURES = {
    "TransactionAmt",
    "V126", "V127", "V132", "V133", "V134", "V135",
    "V306", "V308", "V310", "V312", "V314", "V315", "V317", "V318",
}

TOP_SIGNAL_FEATURES = {
    "C8", "V134", "C4", "V102", "V317", "V91", "C14", "V287",
    "V95", "V295", "V133", "V70", "V126", "C10", "V34", "V97",
    "V294", "V293", "V101", "V312", "V280", "V282", "C11", "V306",
    "V290", "V291", "V103", "C1", "V279", "C13", "V318", "card3",
    "TransactionAmt",
}

FEATURE_RANGES: dict[str, tuple[float, float, int]] = {
    "TransactionAmt": (5.0, 2400.0, 2),
    "TransactionDT": (86400.0, 15800000.0, 0),
    "card2": (100.0, 600.0, 0),
    "card3": (140.0, 210.0, 0),
    "card5": (100.0, 237.0, 0),
    "addr1": (100.0, 540.0, 0),
    "D1": (0.0, 640.0, 0),
    "D15": (0.0, 640.0, 0),
}

# ==============================================================================
# 2. PRESETS & RANDOMIZER
# ==============================================================================


def build_default_values() -> dict[str, Any]:
    """Return a clean baseline with all 85 numeric fields set to 0.0."""
    data: dict[str, Any] = {col: 0.0 for col in NUMERIC_FEATURES}
    for spec in CATEGORICAL_SPECS:
        data[spec["name"]] = spec["default"]
    return data



def build_legitimate_preset() -> dict[str, Any]:
    """Return a realistic low-risk IEEE-CIS transaction profile."""

    data = build_default_values()

    data.update({
        "TransactionDT": 7864752,
        "TransactionAmt": 107.95,
        "ProductCD": "W",
        "card2": 553.0,
        "card3": 150.0,
        "card4": "visa",
        "card5": 226.0,
        "card6": "credit",
        "addr1": 264.0,
        "P_emaildomain": "aol.com",
        "C1": 2.0,
        "C2": 2.0,
        "C4": 0.0,
        "C5": 1.0,
        "C6": 2.0,
        "C7": 0.0,
        "C8": 0.0,
        "C9": 1.0,
        "C10": 0.0,
        "C11": 1.0,
        "C12": 0.0,
        "C13": 9.0,
        "C14": 2.0,
        "D1": 122.0,
        "D15": 216.0,
        "V12": 0.0,
        "V17": 0.0,
        "V18": 0.0,
        "V20": 1.0,
        "V22": 0.0,
        "V30": 1.0,
        "V32": 0.0,
        "V33": 0.0,
        "V34": 0.0,
        "V53": 1.0,
        "V54": 1.0,
        "V61": 1.0,
        "V62": 1.0,
        "V70": 1.0,
        "V75": 1.0,
        "V84": 0.0,
        "V87": 1.0,
        "V90": 1.0,
        "V91": 1.0,
        "V92": 0.0,
        "V94": 0.0,
        "V95": 0.0,
        "V96": 0.0,
        "V97": 0.0,
        "V98": 0.0,
        "V99": 0.0,
        "V100": 0.0,
        "V101": 0.0,
        "V102": 0.0,
        "V103": 0.0,
        "V123": 1.0,
        "V124": 1.0,
        "V126": 0.0,
        "V127": 0.0,
        "V132": 0.0,
        "V133": 0.0,
        "V134": 0.0,
        "V135": 0.0,
        "V279": 0.0,
        "V280": 0.0,
        "V281": 0.0,
        "V282": 0.0,
        "V283": 0.0,
        "V285": 0.0,
        "V287": 0.0,
        "V288": 0.0,
        "V289": 0.0,
        "V290": 1.0,
        "V291": 1.0,
        "V292": 1.0,
        "V293": 0.0,
        "V294": 0.0,
        "V295": 0.0,
        "V296": 0.0,
        "V298": 0.0,
        "V299": 0.0,
        "V306": 0.0,
        "V308": 0.0,
        "V310": 0.0,
        "V312": 0.0,
        "V314": 0.0,
        "V315": 0.0,
        "V317": 0.0,
        "V318": 0.0
    })

    return data


def build_high_risk_preset() -> dict[str, Any]:
    """Return an elevated-risk IEEE-CIS transaction profile."""
    data = build_default_values()
    data.update({
        "TransactionDT": 1621689,
        "TransactionAmt": 11.427,
        "ProductCD": "C",
        "card2": 500.0,
        "card3": 185.0,
        "card4": "mastercard",
        "card5": 102.0,
        "card6": "credit",
        "addr1": None,
        "P_emaildomain": "gmail.com",
        "C1": 14.0,
        "C2": 22.0,
        "C4": 10.0,
        "C5": 0.0,
        "C6": 10.0,
        "C7": 10.0,
        "C8": 14.0,
        "C9": 0.0,
        "C10": 11.0,
        "C11": 20.0,
        "C12": 20.0,
        "C13": 6.0,
        "C14": 4.0,
        "D1": 0.0,
        "D15": 0.0,
        "V12": 0.0,
        "V17": 1.0,
        "V18": 1.0,
        "V20": 1.0,
        "V22": 1.0,
        "V30": 0.0,
        "V32": 1.0,
        "V33": 1.0,
        "V34": 1.0,
        "V53": 0.0,
        "V54": 0.0,
        "V61": 1.0,
        "V62": 1.0,
        "V70": 0.0,
        "V75": 0.0,
        "V84": 1.0,
        "V87": 2.0,
        "V90": 0.0,
        "V91": 0.0,
        "V92": 1.0,
        "V94": 1.0,
        "V95": 1.0,
        "V96": 1.0,
        "V97": 1.0,
        "V98": 0.0,
        "V99": 0.0,
        "V100": 0.0,
        "V101": 1.0,
        "V102": 1.0,
        "V103": 1.0,
        "V123": 2.0,
        "V124": 2.0,
        "V126": 11.426799774169922,
        "V127": 11.426799774169922,
        "V132": 11.426799774169922,
        "V133": 11.426799774169922,
        "V134": 11.426799774169922,
        "V135": 0.0,
        "V279": 0.0,
        "V280": 0.0,
        "V281": 0.0,
        "V282": 1.0,
        "V283": 1.0,
        "V285": 0.0,
        "V287": 0.0,
        "V288": 0.0,
        "V289": 0.0,
        "V290": 1.0,
        "V291": 1.0,
        "V292": 1.0,
        "V293": 0.0,
        "V294": 0.0,
        "V295": 0.0,
        "V296": 0.0,
        "V298": 0.0,
        "V299": 0.0,
        "V306": 0.0,
        "V308": 0.0,
        "V310": 0.0,
        "V312": 0.0,
        "V314": 0.0,
        "V315": 0.0,
        "V317": 0.0,
        "V318": 0.0
    })

    return data



def build_random_values() -> dict[str, Any]:
    """Generate randomized realistic values across all 89 IEEE-CIS features."""
    data: dict[str, Any] = {}
    for spec in CATEGORICAL_SPECS:
        data[spec["name"]] = random.choice(spec["options"])

    for col in NUMERIC_FEATURES:
        if col in FEATURE_RANGES:
            lo, hi, dec = FEATURE_RANGES[col]
        elif col in MONETARY_FEATURES:
            lo, hi, dec = (0.0, 3200.0, 2)
        elif col.startswith("C"):
            lo, hi, dec = (0.0, 20.0, 0)
        else:
            lo, hi, dec = (0.0, 6.0, 0)

        # Keep Vesta/Count distributions realistically sparse (~30% zeros)
        if (col.startswith("V") or col.startswith("C")) and random.random() < 0.30:
            data[col] = 0.0
        else:
            val = random.uniform(lo, hi)
            data[col] = round(val, dec) if dec > 0 else float(round(val))
    return data


# ==============================================================================
# 3. STATE MANAGEMENT & STRICT PAYLOAD BUILDER
# ==============================================================================


def apply_values_to_state(values: dict[str, Any]) -> None:
    """Populate Streamlit widget keys so all inputs immediately sync."""
    for col in NUMERIC_FEATURES:
        raw = values.get(col, 0.0)
        try:
            num = float(raw)
            if not math.isfinite(num):
                num = 0.0
        except (TypeError, ValueError):
            num = 0.0
        st.session_state[f"num_{col}"] = num

    for spec in CATEGORICAL_SPECS:
        col = spec["name"]
        val = str(values.get(col, spec["default"]) or spec["default"]).strip()
        if val in spec["options"]:
            st.session_state[f"cat_sel_{col}"] = val
            st.session_state[f"cat_custom_{col}"] = ""
        else:
            st.session_state[f"cat_sel_{col}"] = CUSTOM_OPTION_LABEL
            st.session_state[f"cat_custom_{col}"] = val


def init_session_state() -> None:
    if "initialized" not in st.session_state:
        st.session_state["initialized"] = True
        st.session_state["api_base_url"] = DEFAULT_API_URL
        st.session_state["last_health"] = None
        st.session_state["last_prediction"] = None
        st.session_state["last_error"] = None
        st.session_state["history"] = []
        st.session_state["active_preset_label"] = "Sample Legitimate Transaction"
        apply_values_to_state(build_legitimate_preset())


def build_strict_payload() -> dict[str, dict[str, Any]]:
    """Build exact 89-key payload inside {'features': {...}} with zero missing/extra keys."""
    data: dict[str, Any] = {}

    for col in NUMERIC_FEATURES:
        raw = st.session_state.get(f"num_{col}", 0.0)
        try:
            val = float(0.0 if raw is None else raw)
            data[col] = val if math.isfinite(val) else 0.0
        except (TypeError, ValueError):
            data[col] = 0.0

    for spec in CATEGORICAL_SPECS:
        col = spec["name"]
        sel = st.session_state.get(f"cat_sel_{col}", spec["default"])
        if sel == CUSTOM_OPTION_LABEL:
            custom_val = str(st.session_state.get(f"cat_custom_{col}", "")).strip()
            data[col] = custom_val or "Other"
        else:
            data[col] = str(sel).strip() or spec["default"]

    return {"features": data}


# ==============================================================================
# 4. API CLIENT HELPERS
# ==============================================================================


def normalize_url(url: str) -> str:
    cleaned = (url or "").strip().rstrip("/")
    return cleaned or DEFAULT_API_URL


def fetch_health(base_url: str) -> dict[str, Any]:
    url = f"{normalize_url(base_url)}/health"
    start = time.perf_counter()
    try:
        resp = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
        latency_ms = round((time.perf_counter() - start) * 1000)
        body = resp.json() if resp.content else {}
        if resp.status_code != 200:
            return {
                "ok": False,
                "status": f"HTTP {resp.status_code}",
                "model_loaded": False,
                "latency_ms": latency_ms,
                "error": format_api_error(resp.status_code, body),
            }
        return {
            "ok": str(body.get("status", "")).lower() == "healthy" and body.get("model_loaded") is True,
            "status": body.get("status", "unknown"),
            "model_loaded": bool(body.get("model_loaded", False)),
            "latency_ms": latency_ms,
            "error": None,
        }
    except requests.RequestException as exc:
        return {
            "ok": False,
            "status": "offline",
            "model_loaded": False,
            "latency_ms": None,
            "error": str(exc),
        }


def call_predict(base_url: str, payload: dict[str, dict[str, Any]]) -> tuple[dict[str, Any] | None, str | None]:
    url = f"{normalize_url(base_url)}/predict"
    start = time.perf_counter()
    try:
        resp = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
        latency_ms = round((time.perf_counter() - start) * 1000)
        try:
            body = resp.json()
        except ValueError:
            body = {"detail": resp.text or f"Non-JSON response (HTTP {resp.status_code})"}

        if not resp.ok:
            return None, format_api_error(resp.status_code, body)

        body["latency_ms"] = latency_ms
        return body, None
    except requests.RequestException as exc:
        return None, f"Unable to reach FastAPI backend at {url}: {exc}"


def format_api_error(status_code: int, body: Any) -> str:
    if not isinstance(body, dict):
        return f"HTTP {status_code}: {body}"
    detail = body.get("detail")
    if isinstance(detail, str):
        return f"HTTP {status_code}: {detail}"
    if isinstance(detail, dict):
        msg = detail.get("message", "Validation error")
        features = detail.get("features")
        if isinstance(features, list) and features:
            preview = ", ".join(map(str, features[:8]))
            suffix = f" (+{len(features) - 8} more)" if len(features) > 8 else ""
            return f"HTTP {status_code}: {msg} [{preview}{suffix}]"
        return f"HTTP {status_code}: {msg}"
    return f"HTTP {status_code}: {json.dumps(body)}"


# ==============================================================================
# 5. STYLING & VISUAL COMPONENTS
# ==============================================================================


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 3rem;
            max-width: 1400px;
        }
        .hero-header {
            background: radial-gradient(circle at top left, rgba(99,102,241,0.22), rgba(15,23,42,0.88) 55%),
                        linear-gradient(135deg, rgba(15,23,42,0.95), rgba(7,11,20,0.98));
            border: 1px solid rgba(148,163,184,0.18);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.1rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 1rem;
        }
        .hero-title {
            font-size: 1.5rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            margin: 0;
            color: #f8fafc;
        }
        .hero-badge {
            display: inline-block;
            font-size: 0.7rem;
            font-weight: 600;
            letter-spacing: 0.07em;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
            background: rgba(99,102,241,0.2);
            border: 1px solid rgba(99,102,241,0.45);
            color: #c7d2fe;
            vertical-align: middle;
            margin-left: 0.5rem;
        }
        .hero-sub {
            margin: 0.25rem 0 0;
            color: #94a3b8;
            font-size: 0.88rem;
        }
        .health-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.45rem 0.9rem;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 600;
            border: 1px solid rgba(148,163,184,0.25);
            background: rgba(15,23,42,0.9);
            color: #e2e8f0;
        }
        .health-pill.ok {
            border-color: rgba(16,185,129,0.45);
            background: rgba(16,185,129,0.12);
            color: #6ee7b7;
        }
        .health-pill.warn {
            border-color: rgba(245,158,11,0.45);
            background: rgba(245,158,11,0.12);
            color: #fcd34d;
        }
        .health-pill.err {
            border-color: rgba(244,63,94,0.45);
            background: rgba(244,63,94,0.12);
            color: #fda4af;
        }
        .dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
            background: currentColor;
        }
        .verdict-card {
            border-radius: 14px;
            padding: 1rem 1.15rem;
            text-align: center;
            border: 1px solid rgba(148,163,184,0.2);
            background: rgba(15,23,42,0.75);
            margin-top: 0.35rem;
            margin-bottom: 0.75rem;
        }
        .verdict-card.fraud {
            border-color: rgba(244,63,94,0.5);
            background: linear-gradient(180deg, rgba(244,63,94,0.16), rgba(15,23,42,0.85));
        }
        .verdict-card.legit {
            border-color: rgba(16,185,129,0.45);
            background: linear-gradient(180deg, rgba(16,185,129,0.15), rgba(15,23,42,0.85));
        }
        .verdict-pill {
            display: inline-block;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 0.18rem 0.65rem;
            border-radius: 999px;
            margin-bottom: 0.4rem;
        }
        .verdict-card.fraud .verdict-pill {
            background: rgba(244,63,94,0.25);
            color: #fda4af;
        }
        .verdict-card.legit .verdict-pill {
            background: rgba(16,185,129,0.22);
            color: #6ee7b7;
        }
        .verdict-card.idle .verdict-pill {
            background: rgba(148,163,184,0.18);
            color: #cbd5e1;
        }
        .verdict-heading {
            font-size: 1.25rem;
            font-weight: 700;
            color: #f8fafc;
            margin: 0;
        }
        .verdict-caption {
            font-size: 0.82rem;
            color: #94a3b8;
            margin-top: 0.3rem;
        }
        .section-caption {
            color: #94a3b8;
            font-size: 0.82rem;
            margin-top: -0.25rem;
            margin-bottom: 0.75rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def build_risk_gauge(probability: float | None) -> go.Figure:
    pct = (probability * 100.0) if probability is not None else 0.0
    if probability is None:
        bar_color = "#475569"
    elif pct >= 65:
        bar_color = "#F43F5E"
    elif pct >= 35:
        bar_color = "#F59E0B"
    else:
        bar_color = "#10B981"

    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=pct,
            number={
                "suffix": "%",
                "valueformat": ".1f",
                "font": {"size": 36, "color": "#F8FAFC"},
            },
            title={"text": "Fraud Probability", "font": {"size": 13, "color": "#94A3B8"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#475569", "tickfont": {"color": "#94A3B8", "size": 10}},
                "bar": {"color": bar_color, "thickness": 0.32},
                "bgcolor": "rgba(15, 23, 42, 0.7)",
                "borderwidth": 1,
                "bordercolor": "rgba(148, 163, 184, 0.2)",
                "steps": [
                    {"range": [0, 35], "color": "rgba(16, 185, 129, 0.14)"},
                    {"range": [35, 65], "color": "rgba(245, 158, 11, 0.14)"},
                    {"range": [65, 100], "color": "rgba(244, 63, 94, 0.16)"},
                ],
                "threshold": {
                    "line": {"color": "#E2E8F0", "width": 2},
                    "thickness": 0.75,
                    "value": pct,
                },
            },
        )
    )
    fig.update_layout(
        height=230,
        margin=dict(l=22, r=22, t=34, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render_health_pill_html(health: dict[str, Any] | None) -> str:
    if not health:
        return '<span class="health-pill"><span class="dot"></span>Checking API…</span>'
    if health["ok"]:
        lat = f" · {health['latency_ms']}ms" if health.get("latency_ms") is not None else ""
        return f'<span class="health-pill ok"><span class="dot"></span>API Healthy · Model Loaded{lat}</span>'
    if health.get("status") == "offline":
        return '<span class="health-pill err"><span class="dot"></span>Backend Offline</span>'
    return f'<span class="health-pill warn"><span class="dot"></span>Status: {health.get("status")} · Model Loaded: {health.get("model_loaded")}</span>'


# ==============================================================================
# 6. CALLBACKS FOR PRESETS, RANDOMIZER & RESET
# ==============================================================================


def on_load_legit() -> None:
    apply_values_to_state(build_legitimate_preset())
    st.session_state["active_preset_label"] = "Sample Legitimate Transaction"
    st.session_state["last_error"] = None


def on_load_high_risk() -> None:
    apply_values_to_state(build_high_risk_preset())
    st.session_state["active_preset_label"] = "Sample High-Risk Transaction"
    st.session_state["last_error"] = None


def on_randomize() -> None:
    apply_values_to_state(build_random_values())
    st.session_state["active_preset_label"] = "Randomized Values (89 Features)"
    st.session_state["last_error"] = None


def on_reset_defaults() -> None:
    apply_values_to_state(build_default_values())
    st.session_state["active_preset_label"] = "Defaults (All Numeric = 0)"
    st.session_state["last_error"] = None


def on_reset_api_url() -> None:
    st.session_state["api_base_url"] = DEFAULT_API_URL
    st.session_state["last_health"] = fetch_health(DEFAULT_API_URL)


# ==============================================================================
# 7. MAIN APPLICATION
# ==============================================================================


def main() -> None:
    st.set_page_config(
        page_title="FraudGuard · IEEE-CIS Fraud Detection",
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()
    init_session_state()

    # --- Sidebar: Settings & Health ---
    with st.sidebar:
        st.markdown("### ⚙️ Backend Settings")
        configured_url = st.text_input(
            "FastAPI Base URL",
            key="api_base_url",
            help=f"Initialized from API_BASE_URL / API_URL env var (default: {DEFAULT_API_URL}).",
        )
        effective_url = normalize_url(configured_url)

        col_sb1, col_sb2 = st.columns(2)
        with col_sb1:
            if st.button("🔄 Refresh Health", width="stretch"):
                st.session_state["last_health"] = fetch_health(effective_url)
        with col_sb2:
            st.button(
                "↩️ Env Default",
                width="stretch",
                on_click=on_reset_api_url,
            )

        if st.session_state["last_health"] is None:
            st.session_state["last_health"] = fetch_health(effective_url)

        health = st.session_state["last_health"]
        st.markdown(render_health_pill_html(health), unsafe_allow_html=True)
        if health and health.get("error"):
            st.caption(f"Detail: `{health['error']}`")

        st.divider()
        st.markdown("### 📋 Contract Integrity")
        payload_preview = build_strict_payload()
        non_zero_count = sum(1 for col in NUMERIC_FEATURES if payload_preview["features"][col] != 0)
        st.metric("Payload Keys", f"{len(payload_preview['features'])} / 89")
        st.metric("Active Non-Zero Numeric", f"{non_zero_count} / 85")
        st.caption(f"Active Profile: **{st.session_state['active_preset_label']}**")

        if st.session_state["history"]:
            st.divider()
            st.markdown("### 🕒 Recent Predictions")
            for idx, entry in enumerate(st.session_state["history"][:5]):
                tag = "🚨 FRAUD" if entry["prediction"] == 1 else "✅ LEGIT"
                st.caption(
                    f"**{tag}** · {entry['prob_pct']} · `${entry['amount']:.2f}` ({entry['product']}) · {entry['time']}"
                )
            if st.button("Clear History", width="stretch"):
                st.session_state["history"] = []
                st.rerun()

    # --- Top Hero Banner ---
    health = st.session_state["last_health"]
    st.markdown(
        f"""
        <div class="hero-header">
            <div>
                <h1 class="hero-title">
                    🛡️ FraudGuard
                    <span class="hero-badge">IEEE-CIS · 89 FEATURES</span>
                </h1>
                <p class="hero-sub">
                    Real-time Transaction Fraud Scoring Console connected to <code>{effective_url}</code>
                </p>
            </div>
            <div>
                {render_health_pill_html(health)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Quick-Fill, Randomize & Search Toolbar ---
    st.markdown("#### Quick-Fill Controls & Feature Lookup")
    b1, b2, b3, b4 = st.columns(4)
    with b1:
        st.button(
            "✅ Load Sample Legitimate",
            on_click=on_load_legit,
            width="stretch",
        )
    with b2:
        st.button(
            "🚨 Load Sample High-Risk",
            on_click=on_load_high_risk,
            width="stretch",
        )
    with b3:
        st.button(
            "🎲 Randomize Values",
            on_click=on_randomize,
            type="secondary",
            width="stretch",
        )
    with b4:
        st.button(
            "↺ Reset / Fill Defaults (0)",
            on_click=on_reset_defaults,
            width="stretch",
        )

    f_col1, f_col2 = st.columns([3, 1])
    with f_col1:
        search_query = st.text_input(
            "Search / jump to feature",
            placeholder="Filter features (e.g. TransactionAmt, C8, V317, ProductCD)…",
            label_visibility="collapsed",
        ).strip().lower()
    with f_col2:
        top_signals_only = st.toggle("★ Top Signals Only", value=False)

    st.divider()

    # --- Main Two-Column Workspace ---
    left_col, right_col = st.columns([1.45, 0.95], gap="large")

    with left_col:
        # 1. Categorical Signals (4 fields)
        st.markdown("#### 1. Categorical Signals (4)")
        st.markdown(
            '<p class="section-caption">Select from common IEEE-CIS categories or choose <em>Custom text…</em> to enter any value.</p>',
            unsafe_allow_html=True,
        )

        visible_cats = [
            spec
            for spec in CATEGORICAL_SPECS
            if (not search_query or search_query in spec["name"].lower() or search_query in spec["label"].lower())
        ]

        if visible_cats:
            cat_cols = st.columns(2)
            for idx, spec in enumerate(visible_cats):
                col_name = spec["name"]
                with cat_cols[idx % 2]:
                    options = spec["options"] + [CUSTOM_OPTION_LABEL]
                    selected = st.selectbox(
                        f"**{col_name}** · {spec['label']}",
                        options=options,
                        key=f"cat_sel_{col_name}",
                        help=spec["hint"],
                    )
                    if selected == CUSTOM_OPTION_LABEL:
                        st.text_input(
                            f"Custom value for {col_name}",
                            key=f"cat_custom_{col_name}",
                            placeholder=f"Enter custom {col_name}…",
                        )
        else:
            st.info("No categorical fields match the current search.")

        st.markdown("---")

        # 2. Numeric Features (85 fields)
        st.markdown("#### 2. Numeric Features (85)")
        section_choice = st.segmented_control(
            "Feature Group",
            options=["All Sections (85)", "Transaction & Card (8)", "Count Features (13)", "Vesta Features (64)"],
            default="All Sections (85)",
            label_visibility="collapsed",
        )

        section_filter_map = {
            "All Sections (85)": None,
            "Transaction & Card (8)": "Transaction & Card Info",
            "Count Features (13)": "Count Features (C1–C14)",
            "Vesta Features (64)": "Vesta Features (V12–V318)",
        }
        chosen_section_id = section_filter_map.get(section_choice)

        rendered_any_numeric = False
        for section in NUMERIC_SECTIONS:
            if chosen_section_id and section["id"] != chosen_section_id:
                continue

            filtered_feats = [
                feat
                for feat in section["features"]
                if (not search_query or search_query in feat.lower())
                and (not top_signals_only or feat in TOP_SIGNAL_FEATURES)
            ]

            if not filtered_feats:
                continue

            rendered_any_numeric = True
            active_in_sec = sum(
                1 for feat in section["features"] if st.session_state.get(f"num_{feat}", 0.0) != 0.0
            )
            expander_label = (
                f"{section['id']}  —  {len(filtered_feats)} shown · {active_in_sec} non-zero"
            )
            expand_by_default = (
                bool(search_query)
                or top_signals_only
                or chosen_section_id is not None
                or section["id"] != "Vesta Features (V12–V318)"
            )

            with st.expander(expander_label, expanded=expand_by_default):
                st.caption(section["subtitle"])
                num_cols = st.columns(4 if len(filtered_feats) >= 4 else len(filtered_feats))
                for idx, feat in enumerate(filtered_feats):
                    with num_cols[idx % len(num_cols)]:
                        label = f"★ {feat}" if feat in TOP_SIGNAL_FEATURES else feat
                        is_money = feat in MONETARY_FEATURES
                        st.number_input(
                            label,
                            key=f"num_{feat}",
                            step=0.01 if is_money else 1.0,
                            format="%.2f" if is_money else "%g",
                        )

        if not rendered_any_numeric:
            st.warning("No numeric features match your search or filter.")

    # --- Right Column: Prediction & Risk Gauge ---
    with right_col:
        with st.container(border=True):
            st.markdown("#### Fraud Risk Assessment")
            st.caption(f"Endpoint: `POST {effective_url}/predict` · Strict 89-key schema")

            if st.button("⚡ Analyze Transaction", type="primary", width="stretch"):
                payload = build_strict_payload()
                with st.spinner("Scoring 89 features…"):
                    pred_res, pred_err = call_predict(effective_url, payload)
                if pred_err:
                    st.session_state["last_error"] = pred_err
                else:
                    st.session_state["last_error"] = None
                    st.session_state["last_prediction"] = pred_res
                    prob = pred_res.get("fraud_probability")
                    prob_pct = f"{prob * 100:.1f}%" if isinstance(prob, (int, float)) else "N/A"
                    st.session_state["history"].insert(
                        0,
                        {
                            "time": datetime.now().strftime("%H:%M:%S"),
                            "prediction": pred_res.get("prediction", 0),
                            "prob_pct": prob_pct,
                            "amount": payload["features"]["TransactionAmt"],
                            "product": payload["features"]["ProductCD"],
                        },
                    )
                    st.session_state["history"] = st.session_state["history"][:10]

            if st.session_state["last_error"]:
                st.error(st.session_state["last_error"], icon="🚨")

            pred = st.session_state["last_prediction"]
            if pred:
                prob_val = pred.get("fraud_probability")
                prob_float = float(prob_val) if isinstance(prob_val, (int, float)) else None
                is_fraud = int(pred.get("prediction", 0)) == 1
                result_text = pred.get(
                    "result",
                    "Fraudulent Transaction" if is_fraud else "Legitimate Transaction",
                )

                st.plotly_chart(
                    build_risk_gauge(prob_float),
                    width="stretch",
                    config={"displayModeBar": False},
                )

                card_cls = "fraud" if is_fraud else "legit"
                pill_text = "High Fraud Signal" if is_fraud else "Verified Low Risk"
                caption_text = (
                    "Model flagged elevated fraud probability across velocity and amount signals."
                    if is_fraud
                    else "Transaction profile aligns with legitimate IEEE-CIS patterns."
                )
                st.markdown(
                    f"""
                    <div class="verdict-card {card_cls}">
                        <span class="verdict-pill">{pill_text}</span>
                        <div class="verdict-heading">{result_text}</div>
                        <div class="verdict-caption">{caption_text}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                m1, m2, m3 = st.columns(3)
                m1.metric("Prediction", str(pred.get("prediction", "—")))
                m2.metric(
                    "Probability",
                    f"{prob_float * 100:.2f}%" if prob_float is not None else "N/A",
                )
                m3.metric("Latency", f"{pred.get('latency_ms', '—')} ms")
            else:
                st.plotly_chart(
                    build_risk_gauge(None),
                    width="stretch",
                    config={"displayModeBar": False},
                )
                st.markdown(
                    """
                    <div class="verdict-card idle">
                        <span class="verdict-pill">Awaiting Scoring</span>
                        <div class="verdict-heading">Ready to Analyze</div>
                        <div class="verdict-caption">
                            Load a sample preset, click Randomize Values, or edit features and press Analyze Transaction.
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # Live Payload Snapshot & JSON Inspector
        current_payload = build_strict_payload()
        d = current_payload["features"]
        with st.container(border=True):
            st.markdown("**Key Signal Snapshot**")
            s1, s2 = st.columns(2)
            s1.metric("TransactionAmt", f"${d['TransactionAmt']:,.2f}")
            s2.metric("ProductCD / card6", f"{d['ProductCD']} · {d['card6']}")
            s3, s4 = st.columns(2)
            s3.metric("C8 / C14", f"{d['C8']:g} / {d['C14']:g}")
            s4.metric("V134 / V317", f"{d['V134']:g} / {d['V317']:g}")

        with st.expander(f"Inspect Strict JSON Payload ({len(d)} keys)", expanded=False):
            st.json(current_payload, expanded=False)


if __name__ == "__main__":
    main()