"""
app.py
======
B2B Contract-to-Billing Revenue Leakage & Discount Waterfall Auditor
Production-ready, layman-friendly multi-tab Streamlit executive dashboard.
"""

from __future__ import annotations

import io
import zipfile
from typing import Dict

import pandas as pd
import streamlit as st

from data_generator import (
    RelationalDataset,
    generate_simulated_dataset,
    validate_uploaded_tables,
)
from research_benchmarks import (
    ASC606_VECTOR_RULES,
    PLAIN_ENGLISH_GLOSSARY,
    REQUIRED_SCHEMAS,
    SIMULATION_PARAMS,
    VERIFIED_BENCHMARKS,
)
from verdict_engine import (
    build_open_leakage_backlog,
    build_remediation_playbooks,
    build_rep_governance_scorecard,
    format_currency,
    generate_audit_notice_memo,
    simulate_12_month_ebitda_recovery,
)
from visualizations import (
    plot_ebitda_recovery_curve,
    plot_leakage_by_vector,
    plot_price_waterfall,
    plot_rep_discount_boxplot,
    plot_rep_discount_governance,
)
from waterfall_reconciliation_engine import run_forensic_reconciliation

# ---------------------------------------------------------------------------
# PAGE CONFIG & EXECUTIVE THEME CSS
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="B2B Contract-to-Billing Revenue Leakage Auditor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .main { background-color: #F8FAFC; }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #FFFFFF;
        padding: 22px 28px;
        border-radius: 12px;
        margin-bottom: 18px;
        border-left: 6px solid #059669;
    }
    .hero-title { font-size: 1.75rem; font-weight: 700; margin: 0 0 6px 0; color: #FFFFFF; }
    .hero-sub { font-size: 1.0rem; color: #CBD5E1; margin: 0 0 10px 0; line-height: 1.45; }
    .source-pill {
        display: inline-block;
        background: rgba(5, 150, 105, 0.22);
        border: 1px solid #34D399;
        color: #A7F3D0;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
    }
    .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 16px 18px;
        height: 100%;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    .kpi-label { font-size: 0.80rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em; color: #475569; margin-bottom: 6px; }
    .kpi-value { font-size: 1.75rem; font-weight: 800; color: #0F172A; line-height: 1.15; margin-bottom: 6px; }
    .kpi-delta-good { font-size: 0.82rem; font-weight: 600; color: #059669; margin-bottom: 8px; }
    .kpi-delta-alert { font-size: 0.82rem; font-weight: 600; color: #DC2626; margin-bottom: 8px; }
    .kpi-delta-warn { font-size: 0.82rem; font-weight: 600; color: #D97706; margin-bottom: 8px; }
    .kpi-caption { font-size: 0.82rem; color: #475569; line-height: 1.35; border-top: 1px solid #F1F5F9; padding-top: 8px; }
    .exec-box {
        background: #FFFFFF;
        border-left: 4px solid #0F172A;
        border-radius: 8px;
        padding: 16px 20px;
        margin: 12px 0;
        border-top: 1px solid #E2E8F0;
        border-right: 1px solid #E2E8F0;
        border-bottom: 1px solid #E2E8F0;
    }
    .action-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #059669;
        border-radius: 8px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def _load_default_dataset() -> RelationalDataset:
    return generate_simulated_dataset(seed=SIMULATION_PARAMS["SEED"])


def _read_uploaded_file(uploaded_file) -> pd.DataFrame:
    if uploaded_file.name.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    return pd.read_csv(uploaded_file)


def _build_csv_zip(dataset: RelationalDataset) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("crm_quotes.csv", dataset.crm_quotes.to_csv(index=False))
        zf.writestr("signed_contracts.csv", dataset.signed_contracts.to_csv(index=False))
        zf.writestr("billing_invoices.csv", dataset.billing_invoices.to_csv(index=False))
        zf.writestr("product_usage_logs.csv", dataset.product_usage_logs.to_csv(index=False))
    return buf.getvalue()


def _filter_dataset(
    dataset: RelationalDataset,
    tiers: list[str],
    regions: list[str],
) -> RelationalDataset:
    q = dataset.crm_quotes.copy()
    if "region" not in q.columns:
        q["region"] = "Unspecified"
    q_filt = q[q["product_tier"].isin(tiers) & q["region"].isin(regions)].copy()
    keep_accounts = set(q_filt["account_id"])
    return RelationalDataset(
        crm_quotes=q_filt,
        signed_contracts=dataset.signed_contracts[
            dataset.signed_contracts["account_id"].isin(keep_accounts)
        ].copy(),
        billing_invoices=dataset.billing_invoices[
            dataset.billing_invoices["account_id"].isin(keep_accounts)
        ].copy(),
        product_usage_logs=dataset.product_usage_logs[
            dataset.product_usage_logs["account_id"].isin(keep_accounts)
        ].copy(),
        dataset_label=dataset.dataset_label,
    )


# ---------------------------------------------------------------------------
# SIDEBAR CONTROLS
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Audit Controls")

    data_source = st.radio(
        "Data Source Mode",
        [
            "Built-in Research-Calibrated Dataset",
            "Upload Custom CSVs / Excel",
        ],
        help="Audit the deterministic 250-account simulation or upload your own 4 relational RevOps tables.",
    )

    active_dataset = _load_default_dataset()

    if data_source == "Upload Custom CSVs / Excel":
        st.caption("Upload all 4 tables matching the schema in Tab 5:")
        up_quotes = st.file_uploader("1. crm_quotes (.csv / .xlsx)", type=["csv", "xlsx"])
        up_contracts = st.file_uploader("2. signed_contracts (.csv / .xlsx)", type=["csv", "xlsx"])
        up_invoices = st.file_uploader("3. billing_invoices (.csv / .xlsx)", type=["csv", "xlsx"])
        up_usage = st.file_uploader("4. product_usage_logs (.csv / .xlsx)", type=["csv", "xlsx"])

        if all([up_quotes, up_contracts, up_invoices, up_usage]):
            uploaded_tables: Dict[str, pd.DataFrame] = {
                "crm_quotes": _read_uploaded_file(up_quotes),
                "signed_contracts": _read_uploaded_file(up_contracts),
                "billing_invoices": _read_uploaded_file(up_invoices),
                "product_usage_logs": _read_uploaded_file(up_usage),
            }
            is_valid, validation_errors = validate_uploaded_tables(uploaded_tables)
            if is_valid:
                st.success("All 4 tables validated with intact foreign keys.")
                active_dataset = RelationalDataset(
                    crm_quotes=uploaded_tables["crm_quotes"],
                    signed_contracts=uploaded_tables["signed_contracts"],
                    billing_invoices=uploaded_tables["billing_invoices"],
                    product_usage_logs=uploaded_tables["product_usage_logs"],
                    dataset_label="User-Uploaded Custom RevOps Dataset",
                )
            else:
                for err in validation_errors:
                    st.error(err)
                st.info("Falling back to built-in research-calibrated dataset until schema errors are resolved.")
        else:
            st.info("Upload all 4 tables to audit custom data (currently showing built-in dataset).")

    st.divider()
    currency_mode = st.radio("Display Currency", ["USD ($)", "INR (₹)"], horizontal=True)
    if "INR" in currency_mode:
        st.caption(f"FX Calibration: 1 USD = ₹{SIMULATION_PARAMS['USD_TO_INR_RATE']:.2f} [Operational Model Parameter]")

    all_tiers = sorted(active_dataset.crm_quotes["product_tier"].dropna().unique().tolist())
    region_col = (
        active_dataset.crm_quotes["region"]
        if "region" in active_dataset.crm_quotes.columns
        else pd.Series(["Unspecified"])
    )
    all_regions = sorted(region_col.dropna().unique().tolist())

    selected_tiers = st.multiselect("Product Tier Filter", all_tiers, default=all_tiers)
    selected_regions = st.multiselect("Region Filter", all_regions, default=all_regions)

    all_vectors = list(ASC606_VECTOR_RULES.keys())
    selected_vectors = st.multiselect("Leak Vector Focus (Backlog)", all_vectors, default=all_vectors)

    min_recovery_prob = st.slider(
        "Minimum Recovery Probability",
        min_value=0,
        max_value=100,
        value=0,
        step=5,
        format="%d%%",
        help="Filter the Open Leakage Backlog to accounts above this collection probability.",
    ) / 100.0

    gross_margin_factor = st.slider(
        "SaaS Gross Margin Factor (EBITDA Flow-Through)",
        min_value=50,
        max_value=95,
        value=int(SIMULATION_PARAMS["DEFAULT_SAAS_GROSS_MARGIN"] * 100),
        step=1,
        format="%d%%",
        help="Operational Model Parameter: share of recovered revenue flowing directly into EBITDA.",
    ) / 100.0

    st.divider()
    with st.expander("Plain-English Glossary", expanded=False):
        for term, definition in PLAIN_ENGLISH_GLOSSARY.items():
            st.markdown(f"**{term}:** {definition}")

# ---------------------------------------------------------------------------
# RUN RECONCILIATION ON FILTERED DATA
# ---------------------------------------------------------------------------
if not selected_tiers or not selected_regions:
    st.warning("Select at least one Product Tier and one Region in the sidebar to run the audit.")
    st.stop()

filtered_dataset = _filter_dataset(active_dataset, selected_tiers, selected_regions)
if filtered_dataset.crm_quotes.empty:
    st.warning("No accounts match the active filters. Broaden your Tier or Region selection.")
    st.stop()

audit = run_forensic_reconciliation(
    filtered_dataset,
    gross_margin_factor=gross_margin_factor,
)
kpis = audit.kpis
fmt_c = lambda v: format_currency(v, currency_mode, compact=True)
fmt_exact = lambda v: format_currency(v, currency_mode, compact=False)

# ---------------------------------------------------------------------------
# TOP BANNER & LAYMAN EXPLAINER
# ---------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="hero-banner">
        <div class="hero-title">B2B Contract-to-Billing Revenue Leakage &amp; Discount Waterfall Auditor</div>
        <div class="hero-sub">
            Every year, B2B companies lose 3%–5% of earned revenue because signed contracts and billing invoices drift apart.
            This auditor reconciles every contract line-by-line to recover pure profit.
        </div>
        <span class="source-pill">Active Dataset: {active_dataset.dataset_label}</span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# ROW 1: 5 ULTRA-CLEAN LAYMAN-FRIENDLY KPI CARDS
# ---------------------------------------------------------------------------
c1, c2, c3, c4, c5 = st.columns(5)

with c1:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">1. True Collectible Revenue</div>
            <div class="kpi-value">{fmt_c(kpis['true_collectible_arr'])}</div>
            <div class="kpi-delta-good">Across {int(kpis['total_accounts'])} audited accounts</div>
            <div class="kpi-caption">Total money customers legally owe based on signed contracts &amp; actual usage.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    leak_pct = kpis["total_leakage_pct_of_collectible"] * 100
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">2. Total Revenue Leakage Found</div>
            <div class="kpi-value" style="color:#DC2626;">{fmt_c(kpis['total_leakage_arr'])}</div>
            <div class="kpi-delta-alert">{leak_pct:.2f}% of ARR (EY Benchmark: 1%–5%)</div>
            <div class="kpi-caption">Uncollected earned revenue &amp; unauthorized discounts billing missed.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c3:
    aff_pct = kpis["affected_accounts_rate"] * 100
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">3. Affected Accounts Rate</div>
            <div class="kpi-value">{aff_pct:.1f}%</div>
            <div class="kpi-delta-warn">{int(kpis['affected_accounts'])} of {int(kpis['total_accounts'])} accts (MGI: 42%)</div>
            <div class="kpi-caption">Share of customer accounts with at least one contract-to-billing discrepancy.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c4:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">4. High-Prob Recoverable Cash</div>
            <div class="kpi-value" style="color:#059669;">{fmt_c(kpis['high_prob_recoverable_cash'])}</div>
            <div class="kpi-delta-good">Backed by &ge;75% recovery score</div>
            <div class="kpi-caption">Leakage supported by enforceable contract clauses recoverable within 60 days.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c5:
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">5. Direct EBITDA Profit Lift</div>
            <div class="kpi-value" style="color:#059669;">{fmt_c(kpis['expected_ebitda_lift'])}</div>
            <div class="kpi-delta-good">At {gross_margin_factor*100:.0f}% SaaS gross margin ($0 CAC)</div>
            <div class="kpi-caption">Net bottom-line profit added if expected leakage is recovered.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.write("")

# ---------------------------------------------------------------------------
# 5 STRUCTURED ANALYTICAL TABS
# ---------------------------------------------------------------------------
tab1, tab2, tab3, tab4, tab5 = st.tabs(
    [
        "1. Executive Price Waterfall",
        "2. Open Leakage Backlog & Forensics",
        "3. Sales Rep Discount Governance",
        "4. What-If EBITDA Simulator",
        "5. Research, ASC 606 & Data Schema",
    ]
)

# ================= TAB 1: EXECUTIVE PRICE WATERFALL =================
with tab1:
    st.plotly_chart(
        plot_price_waterfall(audit.waterfall_summary, currency_mode),
        use_container_width=True,
    )

    top_vec = audit.vector_summary.iloc[0] if not audit.vector_summary.empty else None
    top_vec_name = str(top_vec["leak_vector"]) if top_vec is not None else "N/A"
    top_vec_amt = fmt_c(float(top_vec["leakage_amount"])) if top_vec is not None else "$0"

    st.markdown(
        f"""
        <div class="exec-box">
            <strong>Plain-English Executive Summary (Active Filters):</strong><br/>
            Across <b>{int(kpis['total_accounts'])}</b> audited B2B accounts, customers legally owe
            <b>{fmt_exact(kpis['true_collectible_arr'])}</b>, but billing only invoiced
            <b>{fmt_exact(kpis['actual_invoiced_arr'])}</b>. Including unauthorized sales discount overruns,
            total leakage is <b>{fmt_exact(kpis['total_leakage_arr'])}</b>
            (<b>{kpis['total_leakage_pct_of_collectible']*100:.2f}%</b> of collectible ARR).
            The #1 driver is <b>{top_vec_name}</b> ({top_vec_amt}).
            Separately, <b>{int(kpis['over_billed_accounts'])}</b> account(s) show
            <b>{fmt_exact(kpis['over_billing_risk_arr'])}</b> in Over-Billing Risk that should be refunded proactively to prevent churn.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.plotly_chart(
        plot_leakage_by_vector(audit.vector_summary, currency_mode),
        use_container_width=True,
    )

    st.subheader("Monday-Morning Executive Action Playbook")
    playbooks = build_remediation_playbooks(audit.vector_summary, kpis, currency_mode)
    if playbooks:
        p_cols = st.columns(len(playbooks))
        for col, pb in zip(p_cols, playbooks):
            with col:
                st.markdown(
                    f"""
                    <div class="action-card">
                        <div style="font-size:0.76rem;font-weight:700;color:#059669;">{pb['priority']} &bull; {pb['timeline']}</div>
                        <div style="font-size:0.96rem;font-weight:700;color:#0F172A;margin:4px 0;">{pb['vector'].split(': ', 1)[-1]}</div>
                        <div style="font-size:0.84rem;color:#334155;margin-bottom:8px;">{pb['plain_english']}</div>
                        <div style="font-size:0.82rem;color:#0F172A;"><b>Leak:</b> {pb['leakage_formatted']} ({pb['affected_accounts']} accts)</div>
                        <div style="font-size:0.82rem;color:#059669;"><b>Est. Recovery:</b> {pb['recoverable_formatted']}</div>
                        <div style="font-size:0.76rem;color:#64748B;margin-top:6px;">Owner: {pb['owner']}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

# ================= TAB 2: OPEN LEAKAGE BACKLOG & ACCOUNT FORENSICS =================
with tab2:
    st.subheader("Prioritized Open Leakage Backlog")
    backlog = build_open_leakage_backlog(audit.account_ledger, min_recovery_prob=min_recovery_prob)
    if not backlog.empty:
        backlog = backlog[backlog["primary_leak_vector"].isin(selected_vectors)].reset_index(drop=True)

    search_q = st.text_input("Search by Account ID, Contract ID, or Sales Rep ID", placeholder="e.g., ACC-1012 or REP-03")
    if search_q and not backlog.empty:
        mask = (
            backlog["account_id"].str.contains(search_q, case=False, na=False)
            | backlog["contract_id"].str.contains(search_q, case=False, na=False)
            | backlog["rep_id"].str.contains(search_q, case=False, na=False)
        )
        backlog = backlog[mask].reset_index(drop=True)

    if backlog.empty:
        st.info("No affected accounts match the active filter criteria.")
    else:
        scale = SIMULATION_PARAMS["USD_TO_INR_RATE"] if "INR" in currency_mode else 1.0
        disp = pd.DataFrame(
            {
                "Rank": backlog["priority_rank"],
                "Account ID": backlog["account_id"],
                "Tier": backlog["product_tier"],
                "Region": backlog["region"],
                "Rep ID": backlog["rep_id"],
                "Primary Leak Vector": backlog["primary_leak_vector"],
                f"Total Leakage ({currency_mode})": (backlog["total_leakage_arr"] * scale).round(0),
                "Recovery Prob (%)": (backlog["recovery_probability"] * 100).round(1),
                f"Expected Recoverable ({currency_mode})": (backlog["expected_recoverable_arr"] * scale).round(0),
                "Payment Status": backlog["latest_payment_status"],
                "Monday-Morning Action": backlog["recommended_action"],
            }
        )
        st.dataframe(disp, use_container_width=True, hide_index=True)

        st.download_button(
            label="Download Prioritized Leakage Backlog (CSV)",
            data=disp.to_csv(index=False).encode("utf-8"),
            file_name="open_leakage_backlog.csv",
            mime="text/csv",
        )

        st.divider()
        st.subheader("Account Deep-Dive Inspector: Contract vs. Invoice Audit Receipt")
        selected_acc = st.selectbox(
            "Select an Account ID to inspect line-by-line",
            backlog["account_id"].tolist(),
        )
        row = backlog[backlog["account_id"] == selected_acc].iloc[0]

        left, right = st.columns(2)
        with left:
            st.markdown("#### Signed Contract Terms (What They Agreed to Pay)")
            st.write(f"- **Contract ID / Quote ID:** `{row['contract_id']}` / `{row['quote_id']}`")
            st.write(f"- **Assigned Rep / Tier / Region:** `{row['rep_id']}` | {row['product_tier']} | {row['region']}")
            st.write(f"- **Contracted Seats x List Price:** {int(row['contracted_seats'])} seats × {fmt_exact(row['list_unit_price'])}")
            st.write(
                f"- **Applied Discount vs. Policy Max:** **{row['approved_discount_pct']*100:.1f}%** "
                f"(Policy Cap: {row['policy_max_discount_pct']*100:.1f}%)"
            )
            st.write(f"- **Signed Annual Escalator:** {row['annual_escalator_pct']*100:.1f}% (effective `{row['escalator_effective_date']}`)")
            st.write(f"- **True Collectible ARR:** **{fmt_exact(row['true_collectible_arr'])}**")

        with right:
            st.markdown("#### Actual Billing & Usage Telemetry (What Was Invoiced)")
            st.write(f"- **Actual Invoiced ARR:** **{fmt_exact(row['actual_invoiced_arr'])}**")
            st.write(f"- **Vector 1 (Unauthorized Discount Overrun):** {fmt_exact(row['vector_1_discount_overrun'])}")
            st.write(f"- **Vector 2 (Missed Price Escalator):** {fmt_exact(row['vector_2_missed_escalator'])}")
            st.write(f"- **Vector 3 (Proration & Expired Credit Bugs):** {fmt_exact(row['vector_3_proration_credit'])}")
            st.write(
                f"- **Vector 4 (Unbilled Usage Overages):** {fmt_exact(row['vector_4_unbilled_overage'])} "
                f"({int(row['total_billable_overage_calls']):,} excess API calls; peak {int(row['max_active_seats'])} seats)"
            )
            st.write(
                f"- **Recovery Probability / Expected Cash:** **{row['recovery_probability']*100:.1f}%** "
                f"-> **{fmt_exact(row['expected_recoverable_arr'])}**"
            )

        memo_text = generate_audit_notice_memo(row, currency_mode=currency_mode)
        with st.expander("Preview Formal Audit & Retroactive Billing Notice", expanded=False):
            st.markdown(memo_text)

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label=f"1-Click Download Audit Notice ({selected_acc}.md)",
                data=memo_text.encode("utf-8"),
                file_name=f"audit_notice_{selected_acc}.md",
                mime="text/markdown",
            )
        with dl2:
            st.download_button(
                label=f"1-Click Download Audit Notice ({selected_acc}.txt)",
                data=memo_text.encode("utf-8"),
                file_name=f"audit_notice_{selected_acc}.txt",
                mime="text/plain",
            )

    # Separate Over-Billing Risk Compliance Callout
    over_billed = audit.account_ledger[audit.account_ledger["has_over_billing_risk"]]
    if not over_billed.empty:
        st.warning(
            f"**Billing Compliance Alert (Over-Billing Risk):** {len(over_billed)} account(s) were invoiced "
            f"**{fmt_exact(kpis['over_billing_risk_arr'])}** ABOVE their signed contract entitlement. "
            f"Over-billing is tracked separately from leakage and should be credited back to protect trust and ASC 606 compliance."
        )

# ================= TAB 3: SALES REP DISCOUNT GOVERNANCE =================
with tab3:
    st.subheader("Sales Rep Discount Governance & Policy Floor Audit")
    g1, g2 = st.columns([1.25, 1.0])
    with g1:
        st.plotly_chart(
            plot_rep_discount_governance(audit.rep_stats, currency_mode),
            use_container_width=True,
        )
    with g2:
        st.plotly_chart(
            plot_rep_discount_boxplot(audit.account_ledger),
            use_container_width=True,
        )

    ht = audit.hypothesis_tests
    st.markdown("### SciPy Statistical Verification: Do Rep Overrides Drive Leakage?")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Overridden vs. Compliant Quotes", f"{ht['n_overridden']} vs. {ht['n_compliant']}")
    s2.metric(
        "Welch's t-test (Leakage)",
        f"t = {ht['welch_t_leakage']:.2f}" if ht["welch_t_leakage"] is not None else "N/A",
        f"p = {ht['welch_p_leakage']:.2e}" if ht["welch_p_leakage"] is not None else "",
    )
    s3.metric(
        "Mann-Whitney U (Leakage)",
        f"U = {ht['mwu_u_leakage']:.0f}" if ht["mwu_u_leakage"] is not None else "N/A",
        f"p = {ht['mwu_p_leakage']:.2e}" if ht["mwu_p_leakage"] is not None else "",
    )
    s4.metric(
        "Avg Leakage (Overridden vs. Compliant)",
        fmt_c(ht["mean_leakage_overridden"]),
        f"vs. {fmt_c(ht['mean_leakage_compliant'])} compliant",
    )
    st.info(f"**Plain-English Statistical Verdict:** {ht['plain_english_verdict']}")

    st.subheader("Sales Rep Discount Governance Scorecard")
    scorecard = build_rep_governance_scorecard(audit.rep_stats)
    scale = SIMULATION_PARAMS["USD_TO_INR_RATE"] if "INR" in currency_mode else 1.0
    sc_disp = pd.DataFrame(
        {
            "Rep ID": scorecard["rep_id"],
            "Accounts": scorecard["accounts_managed"],
            "Override Deals": scorecard["override_deals"],
            "Override Rate (%)": (scorecard["override_rate"] * 100).round(1),
            "Avg Applied Disc (%)": (scorecard["avg_approved_discount_pct"] * 100).round(1),
            "Policy Floor (%)": (scorecard["avg_policy_max_pct"] * 100).round(1),
            f"Unauthorized Overrun ({currency_mode})": (scorecard["unauthorized_overrun_arr"] * scale).round(0),
            "Governance Status": scorecard["governance_status"],
            "Recommended Action": scorecard["recommended_governance_action"],
        }
    )
    st.dataframe(sc_disp, use_container_width=True, hide_index=True)

# ================= TAB 4: WHAT-IF EBITDA & RECOVERY SIMULATOR =================
with tab4:
    st.subheader("What-If EBITDA & Cash Flow Recovery Simulator")
    st.caption(
        "Adjust the three operational control levers below to model 12-month cash flow and direct EBITDA profit lift."
    )

    sl1, sl2, sl3 = st.columns(3)
    with sl1:
        esc_fix = st.slider(
            "1. Automated Escalator & Proration Enforcement (%)",
            min_value=0,
            max_value=100,
            value=85,
            step=5,
            format="%d%%",
        )
    with sl2:
        usage_fix = st.slider(
            "2. Automated Usage Metering Sync (%)",
            min_value=0,
            max_value=100,
            value=75,
            step=5,
            format="%d%%",
        )
    with sl3:
        disc_fix = st.slider(
            "3. Deal-Desk Discount Floor Guardrails (%)",
            min_value=0,
            max_value=100,
            value=65,
            step=5,
            format="%d%%",
        )

    sim_df = simulate_12_month_ebitda_recovery(
        audit.waterfall_summary,
        escalator_fix_pct=esc_fix,
        usage_sync_pct=usage_fix,
        discount_guardrail_pct=disc_fix,
        gross_margin_factor=gross_margin_factor,
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("12-Month Cumulative Cash Recovered", fmt_c(float(sim_df["cumulative_cash_recovered"].iloc[-1])))
    m2.metric("12-Month Direct EBITDA Profit Lift", fmt_c(float(sim_df["cumulative_ebitda_lift"].iloc[-1])))
    m3.metric("Run-Rate Monthly EBITDA Added (Month 12)", fmt_c(float(sim_df["monthly_ebitda_lift"].iloc[-1])))

    st.plotly_chart(
        plot_ebitda_recovery_curve(sim_df, currency_mode),
        use_container_width=True,
    )

# ================= TAB 5: RESEARCH METHODOLOGY, ASC 606 & DATA SCHEMA =================
with tab5:
    st.subheader("Verified Industry Benchmarks & Accounting Standards")
    for key, bm in VERIFIED_BENCHMARKS.items():
        st.markdown(
            f"- **{bm['source']}** — *{bm['headline_stat']}*: {bm['detail']} "
            f"([Primary Source]({bm['url']}))"
        )

    st.subheader("ASC 606 / IFRS 15 Mapping to the 4 Forensic Leakage Vectors")
    asc_rows = [
        {
            "Leakage Vector": vec,
            "Plain-English Meaning": info["plain_english"],
            "Accounting Standard": info["standard_ref"],
            "Audit Implication": info["audit_implication"],
        }
        for vec, info in ASC606_VECTOR_RULES.items()
    ]
    st.dataframe(pd.DataFrame(asc_rows), use_container_width=True, hide_index=True)

    st.subheader("Auditable Mathematical Conservation Identities")
    st.latex(r"\text{Gross List ARR} - \text{Policy-Approved Discounts} = \text{Target Contracted ARR}")
    st.latex(r"\text{Target Contracted ARR} - \text{Unauthorized Discount Overrun} = \text{Net Signed Contract ARR}")
    st.latex(
        r"\text{True Collectible ARR} = \text{Net Signed Contract ARR} + \text{Contracted Escalator Uplift} "
        r"+ \text{True Prorated Upgrades} + \text{True Usage Overages} - \text{Valid Credits}"
    )
    st.latex(r"\text{Billing Leakage} = \max(0,\; \text{True Collectible ARR} - \text{Actual Invoiced ARR})")
    st.latex(r"\text{Expected Recoverable EBITDA} = \sum_i \left(\text{Account Leakage}_i \times \text{Recovery Prob}_i\right) \times \text{SaaS Gross Margin}")

    st.subheader("4-Table Relational Schema & Raw CSV Downloads")
    schema_cols = st.columns(2)
    for idx, (tbl_name, cols) in enumerate(REQUIRED_SCHEMAS.items()):
        with schema_cols[idx % 2]:
            st.markdown(f"**`{tbl_name}.csv`**")
            st.code(", ".join(cols), language="text")

    st.download_button(
        label="Download All 4 Relational CSVs (ZIP Bundle)",
        data=_build_csv_zip(active_dataset),
        file_name="b2b_revenue_leakage_4_tables.zip",
        mime="application/zip",
    )
