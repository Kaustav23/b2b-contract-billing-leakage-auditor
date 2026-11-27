"""
visualizations.py
=================
Publication-grade Plotly charts for the B2B Contract-to-Billing Revenue Leakage
& Discount Waterfall Auditor.

Design principles:
  - High-contrast executive palette (Deep Navy, Emerald Green, Crimson, Amber, Slate)
  - Plain-English subtitles explaining what each chart proves
  - Direct data labels with generous margins and zero overlapping text
"""

from __future__ import annotations

from typing import Dict

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from research_benchmarks import SIMULATION_PARAMS
from verdict_engine import format_currency

# Executive Palette
NAVY = "#0F172A"
SLATE = "#475569"
LIGHT_GRID = "#E2E8F0"
EMERALD = "#059669"
CRIMSON = "#DC2626"
AMBER = "#D97706"
BLUE = "#2563EB"
TEAL = "#0D9488"


def _scale_factor(currency_mode: str) -> float:
    return SIMULATION_PARAMS["USD_TO_INR_RATE"] if "INR" in currency_mode else 1.0


def plot_price_waterfall(
    waterfall_summary: Dict[str, float],
    currency_mode: str = "USD ($)",
) -> go.Figure:
    """
    Interactive List-to-Pocket-to-Invoiced Price Waterfall Chart.
    """
    scale = _scale_factor(currency_mode)
    fmt = lambda v: format_currency(v, currency_mode, compact=True)

    gross_list = waterfall_summary["gross_list_arr"]
    policy_disc = -waterfall_summary["policy_approved_discounts"]
    unauth_disc = -waterfall_summary["unauthorized_discount_overrun"]
    net_signed = waterfall_summary["net_signed_contract_arr"]
    earned_additions = (
        waterfall_summary["contracted_escalator_uplift"]
        + waterfall_summary["true_prorated_upgrades"]
        + waterfall_summary["true_usage_overages"]
        - waterfall_summary["valid_credits"]
    )
    true_collectible = waterfall_summary["true_collectible_arr"]
    missed_esc = -waterfall_summary["missed_escalator_leak"]
    proration_cred = -waterfall_summary["proration_credit_leak"]
    unbilled_usage = -waterfall_summary["unbilled_usage_overage_leak"]
    actual_invoiced = waterfall_summary["actual_invoiced_arr"]

    labels = [
        "Gross List<br>ARR",
        "Approved<br>Discounts",
        "Unauthorized<br>Overruns (V1)",
        "Net Signed<br>Contract ARR",
        "Earned Uplifts<br>& Usage",
        "True Collectible<br>ARR",
        "Missed<br>Escalators (V2)",
        "Proration &<br>Credits (V3)",
        "Unbilled<br>Overages (V4)",
        "Actual<br>Invoiced ARR",
    ]
    measures = [
        "absolute",
        "relative",
        "relative",
        "total",
        "relative",
        "total",
        "relative",
        "relative",
        "relative",
        "total",
    ]
    raw_vals = [
        gross_list,
        policy_disc,
        unauth_disc,
        net_signed,
        earned_additions,
        true_collectible,
        missed_esc,
        proration_cred,
        unbilled_usage,
        actual_invoiced,
    ]
    y_vals = [round(v * scale, 2) for v in raw_vals]
    text_labels = [fmt(v) for v in raw_vals]

    fig = go.Figure(
        go.Waterfall(
            name="Price Waterfall",
            orientation="v",
            measure=measures,
            x=labels,
            y=y_vals,
            text=text_labels,
            textposition="outside",
            textfont=dict(size=11, color=NAVY),
            connector=dict(line=dict(color="#94A3B8", width=1, dash="dot")),
            increasing=dict(marker=dict(color=EMERALD)),
            decreasing=dict(marker=dict(color=CRIMSON)),
            totals=dict(marker=dict(color=NAVY)),
            hovertemplate="<b>%{x}</b><br>Amount: %{text}<extra></extra>",
        )
    )

    max_y = max(y_vals) * 1.18 if y_vals else 1.0
    fig.update_layout(
        title=dict(
            text=(
                "List-to-Pocket-to-Invoiced Price Waterfall"
                "<br><sup style='color:#475569'>Traces every dollar from sticker price through discounts, "
                "earned contract uplifts, and billing leaks down to actual invoiced cash</sup>"
            ),
            font=dict(size=17, color=NAVY),
            x=0.01,
        ),
        yaxis=dict(
            title=f"Annualized Value ({currency_mode})",
            gridcolor=LIGHT_GRID,
            range=[0, max_y],
            tickfont=dict(color=SLATE),
        ),
        xaxis=dict(tickfont=dict(size=11, color=NAVY)),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=85, l=65, r=30, b=55),
        height=470,
        showlegend=False,
    )
    return fig


def plot_leakage_by_vector(
    vector_summary: pd.DataFrame,
    currency_mode: str = "USD ($)",
) -> go.Figure:
    """
    Side-by-side horizontal bar chart & donut breakdown of the 4 leakage vectors.
    """
    scale = _scale_factor(currency_mode)
    df = vector_summary.sort_values("leakage_amount", ascending=True).copy()
    short_names = [v.split(": ", 1)[-1] for v in df["leak_vector"]]
    vals_scaled = df["leakage_amount"] * scale
    labels = [
        f"{format_currency(v, currency_mode, compact=True)} ({int(c)} accts)"
        for v, c in zip(df["leakage_amount"], df["affected_accounts"])
    ]
    colors = [AMBER, BLUE, CRIMSON, NAVY][: len(df)]

    fig = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.60, 0.40],
        specs=[[{"type": "bar"}, {"type": "pie"}]],
        horizontal_spacing=0.10,
    )

    fig.add_trace(
        go.Bar(
            y=short_names,
            x=vals_scaled,
            orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=labels,
            textposition="outside",
            textfont=dict(size=11, color=NAVY),
            hovertemplate="<b>%{y}</b><br>Leakage: %{text}<extra></extra>",
            showlegend=False,
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Pie(
            labels=short_names,
            values=vals_scaled,
            hole=0.52,
            marker=dict(colors=colors, line=dict(color="white", width=2)),
            textinfo="percent",
            textfont=dict(size=12),
            hovertemplate="<b>%{label}</b><br>Share: %{percent}<extra></extra>",
            showlegend=True,
        ),
        row=1,
        col=2,
    )

    max_x = float(vals_scaled.max()) * 1.42 if len(vals_scaled) and vals_scaled.max() > 0 else 1.0
    fig.update_xaxes(range=[0, max_x], gridcolor=LIGHT_GRID, title=f"Leakage ({currency_mode})", row=1, col=1)
    fig.update_yaxes(tickfont=dict(size=11, color=NAVY), row=1, col=1)

    fig.update_layout(
        title=dict(
            text=(
                "Revenue Leakage by Root-Cause Vector"
                "<br><sup style='color:#475569'>Where earned revenue is slipping through the cracks "
                "(amount + affected account count)</sup>"
            ),
            font=dict(size=16, color=NAVY),
            x=0.01,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=-0.18, xanchor="center", x=0.78),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=80, l=150, r=30, b=65),
        height=400,
    )
    return fig


def plot_rep_discount_governance(
    rep_stats: pd.DataFrame,
    currency_mode: str = "USD ($)",
) -> go.Figure:
    """
    Rep-level scatter plot comparing average discount variance vs. average deal size.
    Highlights reps driving unauthorized discount stacking without deal-size lift.
    """
    scale = _scale_factor(currency_mode)
    df = rep_stats.copy()
    df["avg_deal_scaled"] = df["avg_deal_size"] * scale
    df["overrun_scaled"] = df["unauthorized_overrun_arr"] * scale
    df["avg_disc_pct_display"] = df["avg_approved_discount_pct"] * 100.0
    df["policy_floor_display"] = df["avg_policy_max_pct"] * 100.0

    colors = [
        CRIMSON if r >= 0.25 else AMBER if r >= 0.12 else EMERALD
        for r in df["override_rate"]
    ]
    sizes = [max(14, min(42, 12 + (v / max(df["unauthorized_overrun_arr"].max(), 1.0)) * 30)) for v in df["unauthorized_overrun_arr"]]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["avg_disc_pct_display"],
            y=df["avg_deal_scaled"],
            mode="markers+text",
            text=df["rep_id"],
            textposition="top center",
            textfont=dict(size=10, color=NAVY),
            marker=dict(
                size=sizes,
                color=colors,
                opacity=0.88,
                line=dict(color="white", width=1.5),
            ),
            customdata=df[["override_deals", "accounts_managed", "unauthorized_overrun_arr"]].values,
            hovertemplate=(
                "<b>%{text}</b><br>"
                "Avg Discount: %{x:.1f}%<br>"
                "Avg Deal Size: %{y:,.0f}<br>"
                "Override Deals: %{customdata[0]} / %{customdata[1]}<extra></extra>"
            ),
        )
    )

    avg_floor = float(df["policy_floor_display"].mean()) if len(df) else 20.0
    fig.add_vline(
        x=avg_floor,
        line_dash="dash",
        line_color=CRIMSON,
        annotation_text=f"Avg Policy Floor ({avg_floor:.1f}%)",
        annotation_position="top right",
        annotation_font=dict(color=CRIMSON, size=11),
    )

    fig.update_layout(
        title=dict(
            text=(
                "Sales Rep Discounting vs. Average Deal Size"
                "<br><sup style='color:#475569'>Bubble size = Unauthorized discount overrun; "
                "Red = High override rate (>=25%). High discounting does NOT yield larger deals.</sup>"
            ),
            font=dict(size=16, color=NAVY),
            x=0.01,
        ),
        xaxis=dict(title="Average Approved Discount (%)", gridcolor=LIGHT_GRID, ticksuffix="%"),
        yaxis=dict(title=f"Average Signed Deal Size ({currency_mode})", gridcolor=LIGHT_GRID),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=80, l=65, r=30, b=55),
        height=430,
        showlegend=False,
    )
    return fig


def plot_rep_discount_boxplot(ledger: pd.DataFrame) -> go.Figure:
    """Box plot comparing discount distribution for Deal-Desk compliant vs overridden quotes."""
    df = ledger.copy()
    df["group"] = df["is_discount_override"].map(
        {True: "Rep-Overridden Quotes (> Policy Floor)", False: "Deal-Desk Compliant Quotes"}
    )
    df["disc_pct"] = df["approved_discount_pct"] * 100.0

    fig = go.Figure()
    for grp, color in [
        ("Deal-Desk Compliant Quotes", EMERALD),
        ("Rep-Overridden Quotes (> Policy Floor)", CRIMSON),
    ]:
        sub = df[df["group"] == grp]
        fig.add_trace(
            go.Box(
                y=sub["disc_pct"],
                name=grp,
                marker_color=color,
                boxmean=True,
                jitter=0.3,
                pointpos=-1.6,
                boxpoints="outliers",
            )
        )

    fig.update_layout(
        title=dict(
            text=(
                "Discount Distribution: Compliant vs. Overridden Quotes"
                "<br><sup style='color:#475569'>Shows how unauthorized stacking shifts pocket price below policy guardrails</sup>"
            ),
            font=dict(size=15, color=NAVY),
            x=0.01,
        ),
        yaxis=dict(title="Applied Discount (%)", gridcolor=LIGHT_GRID, ticksuffix="%"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=75, l=55, r=25, b=45),
        height=390,
        showlegend=False,
    )
    return fig


def plot_ebitda_recovery_curve(
    sim_df: pd.DataFrame,
    currency_mode: str = "USD ($)",
) -> go.Figure:
    """12-Month Cumulative EBITDA & Cash Flow Recovery Curve for Tab 4."""
    scale = _scale_factor(currency_mode)
    cash_cum = sim_df["cumulative_cash_recovered"] * scale
    ebitda_cum = sim_df["cumulative_ebitda_lift"] * scale
    ebitda_monthly = sim_df["monthly_ebitda_lift"] * scale

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=sim_df["month_label"],
            y=ebitda_monthly,
            name="Monthly EBITDA Added",
            marker_color="#93C5FD",
            opacity=0.75,
            hovertemplate="<b>%{x}</b><br>Monthly EBITDA: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sim_df["month_label"],
            y=cash_cum,
            name="Cumulative Cash Flow Recovered",
            mode="lines+markers",
            line=dict(color=NAVY, width=2.5, dash="dot"),
            marker=dict(size=7),
            hovertemplate="<b>%{x}</b><br>Cumulative Cash: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=sim_df["month_label"],
            y=ebitda_cum,
            name="Cumulative Direct EBITDA Profit Lift",
            mode="lines+markers+text",
            line=dict(color=EMERALD, width=3.5),
            marker=dict(size=8),
            text=[
                format_currency(v, currency_mode, compact=True) if i in (2, 5, 8, 11) else ""
                for i, v in enumerate(sim_df["cumulative_ebitda_lift"])
            ],
            textposition="top center",
            textfont=dict(size=11, color=EMERALD),
            hovertemplate="<b>%{x}</b><br>Cumulative EBITDA: %{y:,.0f}<extra></extra>",
        )
    )

    fig.update_layout(
        title=dict(
            text=(
                "12-Month Cumulative Cash Flow & Direct EBITDA Recovery Curve"
                "<br><sup style='color:#475569'>Bottom-line profit recovered at $0 customer acquisition cost "
                "as automated billing controls ramp up</sup>"
            ),
            font=dict(size=16, color=NAVY),
            x=0.01,
        ),
        xaxis=dict(title="Remediation Horizon", tickfont=dict(color=NAVY)),
        yaxis=dict(title=f"Projected Recovery ({currency_mode})", gridcolor=LIGHT_GRID),
        legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(t=80, l=65, r=30, b=75),
        height=440,
    )
    return fig
