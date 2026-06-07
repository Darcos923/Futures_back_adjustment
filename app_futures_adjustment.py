"""
app.py — Futures Back-Adjustment | dxFeed + MultiCharts
========================================================
Streamlit app para ajustar datos continuos de futuros (método Panama aditivo).

Uso:
    streamlit run app.py
"""

import io
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Futures Back-Adjustment",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# ESTILOS
# ─────────────────────────────────────────────
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

    html, body, [class*="css"] {
        font-family: 'IBM Plex Sans', sans-serif;
    }
    .stApp { background-color: #0d1117; }
    section[data-testid="stSidebar"] {
        background-color: #161b22;
        border-right: 1px solid #21262d;
    }
    h1, h2, h3 { font-family: 'IBM Plex Mono', monospace; color: #e6edf3; }
    .metric-card {
        background: #161b22;
        border: 1px solid #21262d;
        border-radius: 8px;
        padding: 16px 20px;
        text-align: center;
    }
    .metric-label {
        font-size: 11px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 6px;
        font-family: 'IBM Plex Mono', monospace;
    }
    .metric-value {
        font-size: 24px;
        font-weight: 600;
        color: #e6edf3;
        font-family: 'IBM Plex Mono', monospace;
    }
    .metric-value.positive { color: #3fb950; }
    .metric-value.negative { color: #f85149; }
    .metric-value.neutral  { color: #58a6ff; }
    .rollover-badge {
        display: inline-block;
        background: #1f2937;
        border: 1px solid #374151;
        border-radius: 4px;
        padding: 2px 8px;
        font-size: 12px;
        font-family: 'IBM Plex Mono', monospace;
        color: #9ca3af;
        margin: 2px;
    }
    .section-title {
        font-family: 'IBM Plex Mono', monospace;
        font-size: 13px;
        color: #8b949e;
        text-transform: uppercase;
        letter-spacing: 2px;
        border-bottom: 1px solid #21262d;
        padding-bottom: 8px;
        margin-bottom: 16px;
    }
    .stDataFrame { border: 1px solid #21262d; border-radius: 8px; }
    div[data-testid="stSelectbox"] label,
    div[data-testid="stFileUploader"] label { color: #8b949e !important; font-size: 12px; }
    .stButton > button {
        background: #238636;
        color: white;
        border: 1px solid #2ea043;
        border-radius: 6px;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 13px;
        padding: 10px 24px;
        width: 100%;
        transition: all 0.2s;
    }
    .stButton > button:hover { background: #2ea043; }
    .stDownloadButton > button {
        background: #0d1117;
        color: #58a6ff;
        border: 1px solid #30363d;
        border-radius: 6px;
        font-family: 'IBM Plex Mono', monospace;
        font-size: 12px;
        width: 100%;
    }
    .stDownloadButton > button:hover { border-color: #58a6ff; }
</style>
""",
    unsafe_allow_html=True,
)


# ─────────────────────────────────────────────
# LÓGICA CORE (reutilizada del script CLI)
# ─────────────────────────────────────────────

ROLLOVER_DATES = {
    "GC": [
        "2015-01-02",
        "2015-03-02",
        "2015-05-01",
        "2015-07-01",
        "2015-09-01",
        "2015-11-02",
        "2016-01-04",
        "2016-03-01",
        "2016-05-02",
        "2016-07-01",
        "2016-09-01",
        "2016-11-01",
        "2017-01-03",
        "2017-03-01",
        "2017-05-01",
        "2017-07-03",
        "2017-09-01",
        "2017-11-01",
        "2018-01-02",
        "2018-03-01",
        "2018-05-01",
        "2018-07-02",
        "2018-09-04",
        "2018-11-01",
        "2019-01-02",
        "2019-03-01",
        "2019-05-01",
        "2019-07-01",
        "2019-09-03",
        "2019-11-01",
        "2020-01-02",
        "2020-03-02",
        "2020-05-01",
        "2020-07-01",
        "2020-09-01",
        "2020-11-02",
        "2021-01-04",
        "2021-03-01",
        "2021-05-03",
        "2021-07-01",
        "2021-09-01",
        "2021-11-01",
        "2022-01-03",
        "2022-03-01",
        "2022-05-02",
        "2022-07-01",
        "2022-09-01",
        "2022-11-01",
        "2023-01-03",
        "2023-03-01",
        "2023-05-01",
        "2023-07-03",
        "2023-09-01",
        "2023-11-01",
        "2024-01-02",
        "2024-03-01",
        "2024-05-01",
        "2024-07-01",
        "2024-09-03",
        "2024-11-01",
        "2025-01-02",
        "2025-03-03",
        "2025-05-01",
        "2025-07-01",
        "2025-09-02",
        "2025-11-03",
    ],
    "ES": [
        "2015-03-13",
        "2015-06-12",
        "2015-09-11",
        "2015-12-11",
        "2016-03-11",
        "2016-06-10",
        "2016-09-09",
        "2016-12-09",
        "2017-03-10",
        "2017-06-09",
        "2017-09-08",
        "2017-12-08",
        "2018-03-09",
        "2018-06-08",
        "2018-09-14",
        "2018-12-14",
        "2019-03-08",
        "2019-06-14",
        "2019-09-13",
        "2019-12-13",
        "2020-03-13",
        "2020-06-12",
        "2020-09-11",
        "2020-12-11",
        "2021-03-12",
        "2021-06-11",
        "2021-09-10",
        "2021-12-10",
        "2022-03-11",
        "2022-06-10",
        "2022-09-09",
        "2022-12-09",
        "2023-03-10",
        "2023-06-09",
        "2023-09-08",
        "2023-12-08",
        "2024-03-08",
        "2024-06-14",
        "2024-09-13",
        "2024-12-13",
        "2025-03-14",
        "2025-06-13",
        "2025-09-12",
        "2025-12-12",
    ],
}
ROLLOVER_DATES["NQ"] = ROLLOVER_DATES["ES"]


@st.cache_data
def load_csv(file_bytes: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(file_bytes), skipinitialspace=True)
    df.columns = [c.strip().strip("<>").strip().lower() for c in df.columns]
    df["datetime"] = pd.to_datetime(
        df["date"] + " " + df["time"], format="%m/%d/%Y %H:%M:%S"
    )
    df = df.sort_values("datetime").reset_index(drop=True)
    df["date_only"] = df["datetime"].dt.normalize()
    return df


def backadjust(df: pd.DataFrame, symbol: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    rollover_dates = [pd.Timestamp(d) for d in ROLLOVER_DATES[symbol]]
    data_start = df["date_only"].min()
    data_end = df["date_only"].max()
    active = [r for r in rollover_dates if data_start < r <= data_end]

    df = df.copy()
    df["open_adj"] = df["open"].astype(float)
    df["high_adj"] = df["high"].astype(float)
    df["low_adj"] = df["low"].astype(float)
    df["close_adj"] = df["close"].astype(float)

    if not active:
        return df, pd.DataFrame()

    log = []
    for r in active:
        before = df[df["date_only"] < r]
        after = df[df["date_only"] >= r]
        if before.empty or after.empty:
            continue
        cb = before.iloc[-1]["close"]
        ca = after.iloc[0]["close"]
        log.append(
            {
                "rollover_date": r.date(),
                "close_before": cb,
                "close_after": ca,
                "gap_applied": round(cb - ca, 4),
                "last_bar_before": before.iloc[-1]["datetime"],
                "first_bar_after": after.iloc[0]["datetime"],
            }
        )

    log_df = pd.DataFrame(log)

    for _, row in log_df.sort_values("rollover_date", ascending=False).iterrows():
        rd = pd.Timestamp(row["rollover_date"])
        mask = df["date_only"] < rd
        total_gap = log_df[pd.to_datetime(log_df["rollover_date"]) >= rd][
            "gap_applied"
        ].sum()
        for col, src in [
            ("open_adj", "open"),
            ("high_adj", "high"),
            ("low_adj", "low"),
            ("close_adj", "close"),
        ]:
            df.loc[mask, col] = df.loc[mask, src] + total_gap

    return df, log_df


def build_adjusted_csv(df: pd.DataFrame) -> bytes:
    out = pd.DataFrame(
        {
            "<Date>": df["datetime"].dt.strftime("%m/%d/%Y"),
            "<Time>": df["datetime"].dt.strftime("%H:%M:%S"),
            "<Open>": df["open_adj"],
            "<High>": df["high_adj"],
            "<Low>": df["low_adj"],
            "<Close>": df["close_adj"],
            "<Volume>": df["volume"],
        }
    )
    return out.to_csv(index=False).encode("utf-8")


def build_chart(df: pd.DataFrame, log_df: pd.DataFrame, symbol: str) -> go.Figure:
    # Downsample a diario
    daily = (
        df.set_index("datetime")
        .resample("D")
        .agg(close=("close", "last"), close_adj=("close_adj", "last"))
        .dropna()
    )

    colors = {
        "bg": "#0d1117",
        "grid": "#21262d",
        "original": "#58a6ff",
        "adjusted": "#3fb950",
        "rollover": "rgba(248,81,73,0.6)",
        "bar_pos": "#3fb950",
        "bar_neg": "#f85149",
    }

    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        row_heights=[0.42, 0.42, 0.16],
        vertical_spacing=0.04,
        subplot_titles=[
            f"{symbol} — Serie original (sin ajustar)",
            f"{symbol} — Serie ajustada (back-adjustment Panama)",
            "Gap por rollover (puntos)",
        ],
    )

    # Panel 1: original
    fig.add_trace(
        go.Scatter(
            x=daily.index,
            y=daily["close"],
            name="Sin ajustar",
            line=dict(color=colors["original"], width=1.5),
        ),
        row=1,
        col=1,
    )

    # Panel 2: ajustado
    fig.add_trace(
        go.Scatter(
            x=daily.index,
            y=daily["close_adj"],
            name="Back-adjusted",
            line=dict(color=colors["adjusted"], width=1.5),
        ),
        row=2,
        col=1,
    )

    # Líneas de rollover en ambos paneles
    if not log_df.empty:
        for _, row in log_df.iterrows():
            rd = pd.Timestamp(row["rollover_date"])
            for panel in [1, 2]:
                fig.add_vline(
                    x=rd,
                    line_width=1,
                    line_dash="dash",
                    line_color=colors["rollover"],
                    row=panel,
                    col=1,
                )

        # Panel 3: gaps
        bar_colors = [
            colors["bar_pos"] if g >= 0 else colors["bar_neg"]
            for g in log_df["gap_applied"]
        ]
        fig.add_trace(
            go.Bar(
                x=pd.to_datetime(log_df["rollover_date"]),
                y=log_df["gap_applied"],
                marker_color=bar_colors,
                name="Gap",
                showlegend=False,
            ),
            row=3,
            col=1,
        )

        fig.add_hline(y=0, line_width=0.5, line_color="#8b949e", row=3, col=1)

    # Estilo global
    fig.update_layout(
        height=720,
        paper_bgcolor=colors["bg"],
        plot_bgcolor=colors["bg"],
        font=dict(family="IBM Plex Mono, monospace", color="#8b949e", size=11),
        legend=dict(
            bgcolor="#161b22",
            bordercolor="#21262d",
            borderwidth=1,
            font=dict(color="#e6edf3", size=11),
        ),
        margin=dict(l=60, r=20, t=60, b=20),
        hovermode="x unified",
    )
    fig.update_xaxes(
        gridcolor=colors["grid"],
        showgrid=True,
        zeroline=False,
        tickfont=dict(size=10),
    )
    fig.update_yaxes(
        gridcolor=colors["grid"],
        showgrid=True,
        zeroline=False,
        tickfont=dict(size=10),
    )
    # Títulos de subplots en blanco
    for ann in fig.layout.annotations:
        ann.font.color = "#e6edf3"
        ann.font.size = 12

    return fig


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("## `FUTURES`\n### Back-Adjustment")
    st.markdown("---")

    st.markdown(
        '<div class="section-title">Configuración</div>', unsafe_allow_html=True
    )

    symbol = st.selectbox(
        "Símbolo",
        ["GC — Gold", "ES — S&P 500", "NQ — Nasdaq 100"],
        index=0,
    )
    symbol_code = symbol.split(" ")[0]

    uploaded = st.file_uploader(
        "CSV de dxFeed",
        type=["csv", "txt"],
        help="Formato esperado: <Date>, <Time>, <Open>, <High>, <Low>, <Close>, <Volume>",
    )

    st.markdown("---")
    st.markdown('<div class="section-title">Método</div>', unsafe_allow_html=True)
    st.markdown("""
    **Panama (aditivo)**  
    Suma/resta el gap en puntos a todos los datos anteriores a cada rollover.
    La serie actual no se modifica, solo el histórico.
    """)

    st.markdown("---")
    st.markdown(
        '<div class="section-title">Rollover dates</div>', unsafe_allow_html=True
    )
    dates_in_calendar = ROLLOVER_DATES[symbol_code]
    st.caption(
        f"{len(dates_in_calendar)} fechas cargadas para {symbol_code} (2015–2025)"
    )


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────
st.markdown("# 📈 Futures Back-Adjustment")
st.markdown(
    "<span style='color:#8b949e;font-size:13px;font-family:IBM Plex Mono,monospace'>"
    "dxFeed · Método Panama · MultiCharts ready</span>",
    unsafe_allow_html=True,
)
st.markdown("---")

if uploaded is None:
    st.markdown(
        """
    <div style='text-align:center;padding:60px 20px;color:#8b949e;'>
        <div style='font-size:48px;margin-bottom:16px;'>📂</div>
        <div style='font-family:IBM Plex Mono,monospace;font-size:14px;'>
            Sube tu CSV de dxFeed desde el panel lateral para comenzar
        </div>
        <div style='font-size:12px;margin-top:8px;color:#484f58;'>
            Columnas esperadas: &lt;Date&gt;, &lt;Time&gt;, &lt;Open&gt;, &lt;High&gt;, &lt;Low&gt;, &lt;Close&gt;, &lt;Volume&gt;
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )
    st.stop()

# ── Cargar y procesar ─────────────────────────
with st.spinner("Cargando datos..."):
    file_bytes = uploaded.read()
    df_raw = load_csv(file_bytes)

with st.spinner("Aplicando back-adjustment..."):
    df_adj, log_df = backadjust(df_raw, symbol_code)

# ── Métricas ──────────────────────────────────
n_rollovers = len(log_df)
total_gap = log_df["gap_applied"].sum() if not log_df.empty else 0
max_gap = log_df["gap_applied"].abs().max() if not log_df.empty else 0
date_range = f"{df_raw['datetime'].min().date()} → {df_raw['datetime'].max().date()}"

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(
        f"""
    <div class="metric-card">
        <div class="metric-label">Filas cargadas</div>
        <div class="metric-value neutral">{len(df_raw):,}</div>
    </div>""",
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        f"""
    <div class="metric-card">
        <div class="metric-label">Rollovers procesados</div>
        <div class="metric-value neutral">{n_rollovers}</div>
    </div>""",
        unsafe_allow_html=True,
    )

with col3:
    cls = "positive" if total_gap >= 0 else "negative"
    st.markdown(
        f"""
    <div class="metric-card">
        <div class="metric-label">Ajuste total acumulado</div>
        <div class="metric-value {cls}">{total_gap:+.2f} pts</div>
    </div>""",
        unsafe_allow_html=True,
    )

with col4:
    st.markdown(
        f"""
    <div class="metric-card">
        <div class="metric-label">Gap máximo individual</div>
        <div class="metric-value">{max_gap:.2f} pts</div>
    </div>""",
        unsafe_allow_html=True,
    )

st.markdown(
    f"<div style='text-align:right;color:#484f58;font-size:11px;"
    f"font-family:IBM Plex Mono,monospace;margin-top:8px;'>"
    f"Rango: {date_range}</div>",
    unsafe_allow_html=True,
)

st.markdown("---")

# ── Gráfica ───────────────────────────────────
st.markdown(
    '<div class="section-title">Comparativa antes / después</div>',
    unsafe_allow_html=True,
)
fig = build_chart(df_adj, log_df, symbol_code)
st.plotly_chart(fig, use_container_width=True)

# ── Log de rollovers ──────────────────────────
if not log_df.empty:
    st.markdown("---")
    st.markdown(
        '<div class="section-title">Log de rollovers detectados</div>',
        unsafe_allow_html=True,
    )

    display_log = log_df.copy()
    display_log["gap_applied"] = display_log["gap_applied"].apply(lambda x: f"{x:+.4f}")
    display_log.columns = [
        "Fecha rollover",
        "Close antes",
        "Close después",
        "Gap aplicado",
        "Última barra antes",
        "Primera barra después",
    ]
    st.dataframe(display_log, use_container_width=True, hide_index=True)

# ── Descarga ──────────────────────────────────
st.markdown("---")
st.markdown(
    '<div class="section-title">Descargar outputs</div>', unsafe_allow_html=True
)

col_a, col_b, col_c = st.columns(3)

with col_a:
    csv_bytes = build_adjusted_csv(df_adj)
    st.download_button(
        label="⬇️ CSV ajustado (MultiCharts)",
        data=csv_bytes,
        file_name=f"{uploaded.name.replace('.csv','')}_adjusted.csv",
        mime="text/csv",
    )

with col_b:
    if not log_df.empty:
        log_bytes = log_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Log de rollovers (.csv)",
            data=log_bytes,
            file_name=f"{uploaded.name.replace('.csv','')}_rollovers.csv",
            mime="text/csv",
        )
    else:
        st.markdown(
            "<div style='color:#484f58;font-size:12px;padding:10px;'>No hay rollovers en el rango</div>",
            unsafe_allow_html=True,
        )

with col_c:
    st.markdown(
        "<div style='color:#484f58;font-size:11px;padding:10px;"
        "font-family:IBM Plex Mono,monospace;'>"
        "La gráfica es interactiva.<br>Usa Plotly para exportarla como PNG.</div>",
        unsafe_allow_html=True,
    )
