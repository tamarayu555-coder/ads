"""Lapisan data untuk Streamlit: master data (di-cache) dan hasil analisis yang tersimpan di results/."""
from __future__ import annotations

import json
import subprocess
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as T
from pipeline import BASE, RESULTS_DIR, build_master

C = T.C


@st.cache_data(show_spinner="Memuat dan memproses 9 tabel dataset Tourism…")
def master() -> dict:
    return build_master()


def ensure_results():
    if not (RESULTS_DIR / "meta.json").exists():
        with st.spinner("Menghitung seluruh hasil analisis notebook untuk pertama kali (± 3–5 menit)…"):
            subprocess.run([sys.executable, str(BASE / "compute_results.py")], check=True, cwd=BASE)
        st.cache_data.clear()


@st.cache_data(show_spinner=False)
def R(name: str) -> pd.DataFrame:
    ensure_results()
    return pd.read_parquet(RESULTS_DIR / f"{name}.parquet")


@st.cache_data(show_spinner=False)
def META() -> dict:
    ensure_results()
    return json.loads((RESULTS_DIR / "meta.json").read_text())


def chi(nama_prefix: str) -> dict:
    df = R("chi_tests")
    row = df[df["Uji"].str.startswith(nama_prefix)]
    return row.iloc[0].to_dict()


# ---------------------------------------------------------------------------
# Komponen visual bersama
# ---------------------------------------------------------------------------
def fmt_p(p: float) -> str:
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return "—"
    if p == 0:
        return "< 10⁻³⁰⁰"
    return f"{p:.2e}" if p < 0.001 else f"{p:.4f}"


def chi_tiles(h: dict):
    pairs = [("n", f"{h['n']:,}"), ("χ²", f"{h['Chi2']:,.1f}"), ("df", f"{h['df']}"), ("p-value", fmt_p(h["p_value"]))]
    if not pd.isna(h.get("p_permutasi")):
        pairs.append(("p permutasi", f"{h['p_permutasi']:.4f}"))
    pairs += [("Cramér's V", f"{h['Cramers_V']:.3f}"), ("% harapan < 5", f"{h['Pct_Expected_<5']:.0f}%")]
    T.stat_tiles(pairs)
    from pipeline import kekuatan
    sig = (h["p_permutasi"] if not pd.isna(h.get("p_permutasi")) else h["p_value"]) < 0.05
    T.spacer(8)
    T.badge_row([("Tolak H₀ (α = 0,05)" if sig else "Gagal tolak H₀", "ok" if sig else "warn"),
                 (f"Kekuatan: {kekuatan(h['Cramers_V'])}", "info")] +
                ([("p dari uji permutasi (banyak sel harapan < 5)", "warn")] if not pd.isna(h.get("p_permutasi")) else []))


def resid_heatmap(resid: pd.DataFrame, title: str, pct: pd.DataFrame | None = None, height: int = 380,
                  row_order=None, col_order=None, pct_label="%"):
    r = resid.copy()
    if row_order:
        r = r.reindex([x for x in row_order if x in r.index])
    if col_order:
        r = r[[c for c in col_order if c in r.columns]]
    lim = max(4.0, float(np.nanmax(np.abs(r.values))))
    if pct is not None:
        p = pct.reindex(index=r.index, columns=r.columns)
        text = [[f"<b>{pv:.1f}{pct_label}</b><br>{zv:+.1f}" for pv, zv in zip(pr, zr)] for pr, zr in zip(p.values, r.values)]
        cd = p.values
        hov = "<b>%{y}</b> · %{x}<br>Proporsi: %{customdata:.1f}" + pct_label + "<br>Residual: %{z:+.2f}<extra></extra>"
    else:
        text = [[f"{zv:+.1f}" for zv in zr] for zr in r.values]
        cd = r.values
        hov = "<b>%{y}</b> · %{x}<br>Residual: %{z:+.2f}<extra></extra>"
    fig = go.Figure(go.Heatmap(
        z=r.values, x=list(r.columns), y=list(r.index), zmid=0, zmin=-lim, zmax=lim, xgap=3, ygap=3,
        colorscale=[[0, C["warning"]], [0.5, "#FFFFFF"], [1, C["primary_2"]]], text=text, texttemplate="%{text}",
        textfont=dict(size=11), customdata=cd, hovertemplate=hov,
        colorbar=dict(title="Residual", thickness=10)))
    fig.update_layout(title=title, yaxis=dict(autorange="reversed"), xaxis=dict(side="top"), plot_bgcolor="white")
    T.show(fig, height)


def stacked_share(df_pct: pd.DataFrame, title: str, colors: dict, height=340, xlabel="Proporsi (%)", minlabel=5):
    fig = go.Figure()
    for c in df_pct.columns:
        fig.add_bar(y=df_pct.index, x=df_pct[c], name=str(c), orientation="h", marker_color=colors.get(c, C["sky"]),
                    text=[f"{v:.0f}%" if v >= minlabel else "" for v in df_pct[c]], textposition="inside",
                    insidetextfont=dict(color="white"), hovertemplate=f"<b>%{{y}}</b><br>{c}: %{{x:.1f}}%<extra></extra>")
    fig.update_layout(barmode="stack", title=title, xaxis=dict(title=xlabel, range=[0, 100]),
                      yaxis=dict(autorange="reversed"), bargap=0.35, legend=dict(traceorder="normal"))
    T.show(fig, height)
