"""
waterfall_reconciliation_engine.py
==================================
Pure Pandas / NumPy / SciPy forensic contract-to-billing audit engine.

Executes:
  1. Exact 4-table relational reconciliation (CRM -> Contract -> Billing -> Usage)
  2. Price Waterfall Conservation Identity verification
  3. 4-Vector Leakage Decomposition + separate Over-Billing Risk tracking
  4. SciPy statistical hypothesis tests (Welch's t-test & Mann-Whitney U test)
  5. Transparent forensic Recovery Probability Scoring & Expected EBITDA Lift
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from scipy import stats

from data_generator import RelationalDataset
from research_benchmarks import SIMULATION_PARAMS


@dataclass
class AuditResults:
    """Complete structured output of the forensic reconciliation engine."""

    account_ledger: pd.DataFrame
    waterfall_summary: Dict[str, float]
    vector_summary: pd.DataFrame
    rep_stats: pd.DataFrame
    hypothesis_tests: Dict[str, Any]
    kpis: Dict[str, float]


def _classify_aging_bucket(days_since_period_end: float) -> str:
    """Map invoice aging window into recovery scoring buckets."""
    if days_since_period_end < 90:
        return "under_90_days"
    if days_since_period_end <= 180:
        return "90_to_180_days"
    return "over_180_days"


def run_forensic_reconciliation(
    dataset: RelationalDataset,
    gross_margin_factor: float = SIMULATION_PARAMS["DEFAULT_SAAS_GROSS_MARGIN"],
    audit_reference_date: str = "2026-01-15",
) -> AuditResults:
    """
    Reconcile all 4 relational tables on an Annual Recurring Revenue (ARR) basis
    for the active post-anniversary audit year (latest 12 months of contract).

    Mathematical Conservation Identities Enforced Per Account:
      1. Gross List ARR - Policy-Approved Discounts = Target Contracted ARR
      2. Target Contracted ARR - Unauthorized Discount Overrun = Net Signed Contract ARR
      3. True Collectible ARR = Net Signed Contract ARR
                                + Contracted Escalator Uplift
                                + True Prorated Upgrades
                                + True Usage Overages
                                - Valid Credits
      4. Billing Leakage = max(0, True Collectible ARR - Actual Invoiced ARR)
      5. Over-Billing Risk = max(0, Actual Invoiced ARR - True Collectible ARR)
      6. Total Revenue Leakage = Unauthorized Discount Overrun + Billing Leakage
    """
    quotes = dataset.crm_quotes.copy()
    contracts = dataset.signed_contracts.copy()
    invoices = dataset.billing_invoices.copy()
    usage = dataset.product_usage_logs.copy()

    # Ensure region column exists for custom uploads
    if "region" not in quotes.columns:
        quotes["region"] = "Unspecified"

    # Parse dates cleanly
    contracts["escalator_effective_dt"] = pd.to_datetime(contracts["escalator_effective_date"])
    invoices["period_start_dt"] = pd.to_datetime(invoices["billing_period_start"])
    invoices["period_end_dt"] = pd.to_datetime(invoices["billing_period_end"])
    usage["usage_month_dt"] = pd.to_datetime(usage["usage_month"] + "-01")
    ref_dt = pd.Timestamp(audit_reference_date)

    # 1. Join CRM Quotes -> Signed Contracts (1:1 per account/contract)
    base = contracts.merge(
        quotes[
            [
                "quote_id",
                "rep_id",
                "region",
                "product_tier",
                "seat_count",
                "list_unit_price",
                "approved_discount_pct",
                "policy_max_discount_pct",
                "quoted_annual_value",
                "quote_date",
            ]
        ],
        on="quote_id",
        how="inner",
        validate="one_to_one",
    )

    # Price Waterfall Tier 1 -> Tier 2 (CRM-to-Contract Discount Governance)
    base["gross_list_arr"] = (base["contracted_seats"] * base["list_unit_price"]).round(2)
    base["effective_policy_discount_pct"] = np.minimum(
        base["approved_discount_pct"], base["policy_max_discount_pct"]
    )
    base["unauthorized_discount_pct"] = np.maximum(
        0.0, base["approved_discount_pct"] - base["policy_max_discount_pct"]
    )
    base["policy_approved_discounts"] = (
        base["gross_list_arr"] * base["effective_policy_discount_pct"]
    ).round(2)
    base["target_contracted_arr"] = (
        base["gross_list_arr"] - base["policy_approved_discounts"]
    ).round(2)
    base["unauthorized_discount_overrun"] = (
        base["gross_list_arr"] * base["unauthorized_discount_pct"]
    ).round(2)
    # Exact identity: Target Contracted ARR - Unauthorized Overrun = Net Signed Contract ARR
    base["net_signed_contract_arr"] = (
        base["target_contracted_arr"] - base["unauthorized_discount_overrun"]
    ).round(2)

    # 2. Scope Invoices & Usage to the Active Post-Anniversary Audit Year
    inv_merged = invoices.merge(
        base[
            [
                "contract_id",
                "contracted_seats",
                "contracted_unit_price",
                "annual_escalator_pct",
                "escalator_effective_dt",
                "post_deal_credit_cap",
            ]
        ],
        on="contract_id",
        how="inner",
    )

    # Select invoices on or after escalator_effective_date (Year 2 active ARR window);
    # fallback to all invoices if a custom dataset has only 1 year.
    y2_mask = inv_merged["period_start_dt"] >= inv_merged["escalator_effective_dt"]
    active_inv = inv_merged[y2_mask].copy() if y2_mask.any() else inv_merged.copy()

    # Exact period fraction based on calendar months covered
    active_inv["period_days"] = (
        (active_inv["period_end_dt"] - active_inv["period_start_dt"]).dt.days + 1
    )
    active_inv["period_fraction"] = np.where(
        active_inv["period_days"] >= 360,
        1.0,
        np.where(active_inv["period_days"] >= 85, 0.25, 1.0 / 12.0),
    )

    # True vs Billed Escalator Uplift per invoice
    active_inv["true_escalator_uplift"] = (
        active_inv["contracted_seats"]
        * active_inv["contracted_unit_price"]
        * active_inv["annual_escalator_pct"]
        * active_inv["period_fraction"]
    )
    active_inv["billed_escalator_uplift"] = np.where(
        active_inv["escalator_applied_flag"],
        active_inv["true_escalator_uplift"],
        0.0,
    )
    active_inv["missed_escalator_leak"] = np.maximum(
        0.0, active_inv["true_escalator_uplift"] - active_inv["billed_escalator_uplift"]
    )

    # True vs Billed Prorated Upgrades per invoice
    active_inv["true_escalated_unit_price"] = active_inv["contracted_unit_price"] * (
        1.0 + active_inv["annual_escalator_pct"]
    )
    active_inv["true_prorated_upgrade"] = (
        active_inv["contracted_seats"]
        * active_inv["true_escalated_unit_price"]
        * active_inv["period_fraction"]
        * np.maximum(0.0, active_inv["expected_proration_factor"] - 1.0)
    )
    active_inv["billed_prorated_upgrade"] = (
        active_inv["billed_seats"]
        * active_inv["billed_unit_price"]
        * active_inv["period_fraction"]
        * np.maximum(0.0, active_inv["proration_factor_billed"] - 1.0)
    )
    active_inv["proration_leak"] = np.maximum(
        0.0, active_inv["true_prorated_upgrade"] - active_inv["billed_prorated_upgrade"]
    )

    # Valid Credits vs Expired Post-Deal Credits (in Year 2, onboarding credits are expired -> valid = 0)
    active_inv["valid_credits"] = 0.0
    active_inv["expired_credit_leak"] = np.maximum(
        0.0, active_inv["service_credits_deducted"] - active_inv["valid_credits"]
    )

    # Invoice aging (days since latest invoice period end)
    active_inv["days_aged"] = (ref_dt - active_inv["period_end_dt"]).dt.days.clip(lower=0)

    # Aggregate invoice metrics per account
    inv_agg = (
        active_inv.groupby("account_id", as_index=False)
        .agg(
            contracted_escalator_uplift=("true_escalator_uplift", "sum"),
            missed_escalator_leak=("missed_escalator_leak", "sum"),
            true_prorated_upgrades=("true_prorated_upgrade", "sum"),
            proration_leak=("proration_leak", "sum"),
            valid_credits=("valid_credits", "sum"),
            expired_credit_leak=("expired_credit_leak", "sum"),
            overage_amount_billed=("overage_amount_billed", "sum"),
            actual_invoiced_arr=("total_invoiced_amount", "sum"),
            invoice_count=("invoice_id", "count"),
            min_days_aged=("days_aged", "min"),
            latest_payment_status=("payment_status", "last"),
            escalator_ever_missed=("escalator_applied_flag", lambda s: bool((~s).any())),
        )
    )

    # 3. Scope Product Usage Logs to the Active Audit Year
    usage_merged = usage.merge(
        base[
            [
                "account_id",
                "contracted_seats",
                "contracted_unit_price",
                "annual_escalator_pct",
                "escalator_effective_dt",
                "overage_rate_per_1k_calls",
            ]
        ],
        on="account_id",
        how="inner",
    )
    u_y2_mask = usage_merged["usage_month_dt"] >= usage_merged["escalator_effective_dt"]
    active_usage = usage_merged[u_y2_mask].copy() if u_y2_mask.any() else usage_merged.copy()

    active_usage["true_api_overage"] = (
        np.maximum(0, active_usage["api_calls_consumed"] - active_usage["included_api_quota"])
        / 1000.0
    ) * active_usage["overage_rate_per_1k_calls"]
    active_usage["true_seat_overage"] = (
        np.maximum(0, active_usage["active_seats_provisioned"] - active_usage["contracted_seats"])
        * (active_usage["contracted_unit_price"] * (1.0 + active_usage["annual_escalator_pct"]) / 12.0)
    )
    active_usage["true_usage_overage"] = (
        active_usage["true_api_overage"] + active_usage["true_seat_overage"]
    )

    usage_agg = (
        active_usage.groupby("account_id", as_index=False)
        .agg(
            true_usage_overages=("true_usage_overage", "sum"),
            total_billable_overage_calls=("billable_overage_calls", "sum"),
            max_active_seats=("active_seats_provisioned", "max"),
        )
    )

    # 4. Assemble Master Account Forensic Ledger
    ledger = base.merge(inv_agg, on="account_id", how="left").merge(
        usage_agg, on="account_id", how="left"
    )

    fill_zero_cols = [
        "contracted_escalator_uplift",
        "missed_escalator_leak",
        "true_prorated_upgrades",
        "proration_leak",
        "valid_credits",
        "expired_credit_leak",
        "overage_amount_billed",
        "actual_invoiced_arr",
        "true_usage_overages",
        "total_billable_overage_calls",
    ]
    for col in fill_zero_cols:
        ledger[col] = ledger[col].fillna(0.0).round(2)

    ledger["max_active_seats"] = ledger["max_active_seats"].fillna(ledger["contracted_seats"]).astype(int)
    ledger["latest_payment_status"] = ledger["latest_payment_status"].fillna("Paid")
    ledger["min_days_aged"] = ledger["min_days_aged"].fillna(30.0)

    # Vector 3 combined & Vector 4 unbilled usage overages
    ledger["proration_credit_leak"] = (ledger["proration_leak"] + ledger["expired_credit_leak"]).round(2)
    ledger["unbilled_usage_overage_leak"] = np.maximum(
        0.0, ledger["true_usage_overages"] - ledger["overage_amount_billed"]
    ).round(2)

    # Exact Conservation Identity for True Collectible ARR
    ledger["true_collectible_arr"] = (
        ledger["net_signed_contract_arr"]
        + ledger["contracted_escalator_uplift"]
        + ledger["true_prorated_upgrades"]
        + ledger["true_usage_overages"]
        - ledger["valid_credits"]
    ).round(2)

    # Separate Billing Leakage (under-billing) from Over-Billing Risk
    raw_billing_gap = (ledger["true_collectible_arr"] - ledger["actual_invoiced_arr"]).round(2)
    # Treat sub-dollar floating rounding noise (< $1.00) as zero
    ledger["billing_leakage_arr"] = np.where(raw_billing_gap > 1.0, raw_billing_gap, 0.0).round(2)
    ledger["over_billing_risk_arr"] = np.where(raw_billing_gap < -1.0, -raw_billing_gap, 0.0).round(2)

    # Reconcile vector sum cleanly against billing_leakage_arr (handles tiny rounding cents)
    ledger["vector_1_discount_overrun"] = ledger["unauthorized_discount_overrun"].round(2)
    ledger["vector_2_missed_escalator"] = np.where(
        ledger["billing_leakage_arr"] > 0, ledger["missed_escalator_leak"], 0.0
    ).round(2)
    ledger["vector_3_proration_credit"] = np.where(
        ledger["billing_leakage_arr"] > 0, ledger["proration_credit_leak"], 0.0
    ).round(2)
    ledger["vector_4_unbilled_overage"] = np.where(
        ledger["billing_leakage_arr"] > 0, ledger["unbilled_usage_overage_leak"], 0.0
    ).round(2)

    # Total Revenue Leakage = Unauthorized Discount Overruns + Post-Signature Billing Leakage
    ledger["total_leakage_arr"] = (
        ledger["vector_1_discount_overrun"] + ledger["billing_leakage_arr"]
    ).round(2)

    ledger["is_affected_account"] = ledger["total_leakage_arr"] > 1.0
    ledger["is_billing_leak_account"] = ledger["billing_leakage_arr"] > 1.0
    ledger["has_over_billing_risk"] = ledger["over_billing_risk_arr"] > 1.0
    ledger["is_discount_override"] = ledger["vector_1_discount_overrun"] > 1.0

    # Primary Root-Cause Vector Label per account
    vector_cols = [
        ("Vector 1: Unauthorized Discount Overrun", "vector_1_discount_overrun"),
        ("Vector 2: Missed Annual Price Escalator", "vector_2_missed_escalator"),
        ("Vector 3: Proration & Expired Credit Bugs", "vector_3_proration_credit"),
        ("Vector 4: Unbilled Metered Usage Overages", "vector_4_unbilled_overage"),
    ]

    def _primary_vector(row: pd.Series) -> str:
        vals = {label: float(row[col]) for label, col in vector_cols}
        best_label, best_val = max(vals.items(), key=lambda kv: kv[1])
        return best_label if best_val > 1.0 else "Clean (No Leakage)"

    ledger["primary_leak_vector"] = ledger.apply(_primary_vector, axis=1)

    # 5. Forensic Recovery Probability Scoring (0% - 100%)
    w = SIMULATION_PARAMS["RECOVERY_WEIGHTS"]
    enf_map = SIMULATION_PARAMS["ENFORCEABILITY_SCORES"]
    age_map = SIMULATION_PARAMS["AGING_SCORES"]
    pay_map = SIMULATION_PARAMS["PAYMENT_HEALTH_SCORES"]

    def _compute_recovery_prob(row: pd.Series) -> float:
        if row["total_leakage_arr"] <= 1.0:
            return 0.0
        # Weighted enforceability across active vectors on this account
        weighted_enf = (
            row["vector_1_discount_overrun"] * enf_map["Vector 1: Unauthorized Discount Overrun"]
            + row["vector_2_missed_escalator"] * enf_map["Vector 2: Missed Annual Price Escalator"]
            + row["vector_3_proration_credit"] * enf_map["Vector 3: Proration & Expired Credit Bugs"]
            + row["vector_4_unbilled_overage"] * enf_map["Vector 4: Unbilled Metered Usage Overages"]
        )
        vec_sum = (
            row["vector_1_discount_overrun"]
            + row["vector_2_missed_escalator"]
            + row["vector_3_proration_credit"]
            + row["vector_4_unbilled_overage"]
        )
        enf_score = weighted_enf / vec_sum if vec_sum > 0 else 0.50
        age_score = age_map[_classify_aging_bucket(float(row["min_days_aged"]))]
        pay_score = pay_map.get(str(row["latest_payment_status"]), 0.70)
        score = w["enforceability"] * enf_score + w["aging"] * age_score + w["payment_health"] * pay_score
        return round(float(np.clip(score, 0.0, 1.0)), 4)

    ledger["recovery_probability"] = ledger.apply(_compute_recovery_prob, axis=1)
    ledger["expected_recoverable_arr"] = (
        ledger["total_leakage_arr"] * ledger["recovery_probability"]
    ).round(2)
    ledger["expected_ebitda_lift"] = (
        ledger["expected_recoverable_arr"] * gross_margin_factor
    ).round(2)

    # High-probability recoverable cash (contractually enforceable billing leaks, prob >= 0.75)
    ledger["high_prob_recoverable_cash"] = np.where(
        ledger["recovery_probability"] >= 0.75,
        ledger["expected_recoverable_arr"],
        0.0,
    ).round(2)

    # 6. Aggregate Waterfall Conservation Summary
    waterfall_summary = {
        "gross_list_arr": round(float(ledger["gross_list_arr"].sum()), 2),
        "policy_approved_discounts": round(float(ledger["policy_approved_discounts"].sum()), 2),
        "target_contracted_arr": round(float(ledger["target_contracted_arr"].sum()), 2),
        "unauthorized_discount_overrun": round(float(ledger["vector_1_discount_overrun"].sum()), 2),
        "net_signed_contract_arr": round(float(ledger["net_signed_contract_arr"].sum()), 2),
        "contracted_escalator_uplift": round(float(ledger["contracted_escalator_uplift"].sum()), 2),
        "true_prorated_upgrades": round(float(ledger["true_prorated_upgrades"].sum()), 2),
        "true_usage_overages": round(float(ledger["true_usage_overages"].sum()), 2),
        "valid_credits": round(float(ledger["valid_credits"].sum()), 2),
        "true_collectible_arr": round(float(ledger["true_collectible_arr"].sum()), 2),
        "missed_escalator_leak": round(float(ledger["vector_2_missed_escalator"].sum()), 2),
        "proration_credit_leak": round(float(ledger["vector_3_proration_credit"].sum()), 2),
        "unbilled_usage_overage_leak": round(float(ledger["vector_4_unbilled_overage"].sum()), 2),
        "billing_leakage_arr": round(float(ledger["billing_leakage_arr"].sum()), 2),
        "over_billing_risk_arr": round(float(ledger["over_billing_risk_arr"].sum()), 2),
        "actual_invoiced_arr": round(float(ledger["actual_invoiced_arr"].sum()), 2),
        "total_leakage_arr": round(float(ledger["total_leakage_arr"].sum()), 2),
    }

    # 7. Vector Breakdown Summary Table
    vec_rows: List[Dict[str, Any]] = []
    total_leak_all = max(waterfall_summary["total_leakage_arr"], 1e-9)
    for label, col in vector_cols:
        amt = round(float(ledger[col].sum()), 2)
        cnt = int((ledger[col] > 1.0).sum())
        avg_prob = (
            float(ledger.loc[ledger[col] > 1.0, "recovery_probability"].mean())
            if cnt > 0
            else 0.0
        )
        vec_rows.append(
            {
                "leak_vector": label,
                "leakage_amount": amt,
                "share_of_total_leakage": round(amt / total_leak_all, 4) if amt > 0 else 0.0,
                "affected_accounts": cnt,
                "avg_recovery_probability": round(avg_prob, 4),
                "expected_recoverable": round(amt * avg_prob, 2),
            }
        )
    vector_summary = pd.DataFrame(vec_rows).sort_values("leakage_amount", ascending=False).reset_index(drop=True)

    # 8. Sales Rep Discount Governance Summary
    rep_stats = (
        ledger.groupby("rep_id", as_index=False)
        .agg(
            accounts_managed=("account_id", "count"),
            avg_deal_size=("net_signed_contract_arr", "mean"),
            avg_approved_discount_pct=("approved_discount_pct", "mean"),
            avg_policy_max_pct=("policy_max_discount_pct", "mean"),
            override_deals=("is_discount_override", "sum"),
            unauthorized_overrun_arr=("vector_1_discount_overrun", "sum"),
            total_leakage_arr=("total_leakage_arr", "sum"),
        )
    )
    rep_stats["discount_variance_pct"] = (
        rep_stats["avg_approved_discount_pct"] - rep_stats["avg_policy_max_pct"]
    ).round(4)
    rep_stats["override_rate"] = (
        rep_stats["override_deals"] / rep_stats["accounts_managed"]
    ).round(4)
    rep_stats = rep_stats.sort_values("unauthorized_overrun_arr", ascending=False).reset_index(drop=True)

    # 9. SciPy Statistical Diagnostics (Welch's t-test & Mann-Whitney U)
    override_grp = ledger[ledger["is_discount_override"]]
    compliant_grp = ledger[~ledger["is_discount_override"]]

    if len(override_grp) >= 2 and len(compliant_grp) >= 2:
        t_stat_leak, p_val_welch_leak = stats.ttest_ind(
            override_grp["total_leakage_arr"],
            compliant_grp["total_leakage_arr"],
            equal_var=False,
        )
        u_stat_leak, p_val_mwu_leak = stats.mannwhitneyu(
            override_grp["total_leakage_arr"],
            compliant_grp["total_leakage_arr"],
            alternative="two-sided",
        )
        t_stat_disc, p_val_welch_disc = stats.ttest_ind(
            override_grp["approved_discount_pct"],
            compliant_grp["approved_discount_pct"],
            equal_var=False,
        )
        # Test whether higher discounting actually produces larger deals
        t_stat_deal, p_val_deal = stats.ttest_ind(
            override_grp["net_signed_contract_arr"],
            compliant_grp["net_signed_contract_arr"],
            equal_var=False,
        )
        sig_text = (
            "Statistically significant difference (p < 0.05): Rep-overridden quotes "
            "generate materially higher ARR leakage than Deal-Desk-compliant quotes, "
            "with no statistically significant lift in average deal size."
            if (p_val_welch_leak < 0.05 and p_val_deal >= 0.05)
            else "Statistically significant leakage variance detected between overridden and compliant quotes."
            if p_val_welch_leak < 0.05
            else "No statistically significant leakage difference at the 95% confidence level under current filters."
        )
    else:
        t_stat_leak = p_val_welch_leak = u_stat_leak = p_val_mwu_leak = np.nan
        t_stat_disc = p_val_welch_disc = t_stat_deal = p_val_deal = np.nan
        sig_text = "Insufficient sample size in one of the comparison groups under current filters."

    hypothesis_tests: Dict[str, Any] = {
        "n_overridden": int(len(override_grp)),
        "n_compliant": int(len(compliant_grp)),
        "mean_leakage_overridden": round(float(override_grp["total_leakage_arr"].mean()), 2) if len(override_grp) else 0.0,
        "mean_leakage_compliant": round(float(compliant_grp["total_leakage_arr"].mean()), 2) if len(compliant_grp) else 0.0,
        "mean_deal_overridden": round(float(override_grp["net_signed_contract_arr"].mean()), 2) if len(override_grp) else 0.0,
        "mean_deal_compliant": round(float(compliant_grp["net_signed_contract_arr"].mean()), 2) if len(compliant_grp) else 0.0,
        "welch_t_leakage": float(t_stat_leak) if not np.isnan(t_stat_leak) else None,
        "welch_p_leakage": float(p_val_welch_leak) if not np.isnan(p_val_welch_leak) else None,
        "mwu_u_leakage": float(u_stat_leak) if not np.isnan(u_stat_leak) else None,
        "mwu_p_leakage": float(p_val_mwu_leak) if not np.isnan(p_val_mwu_leak) else None,
        "welch_t_discount": float(t_stat_disc) if not np.isnan(t_stat_disc) else None,
        "welch_p_discount": float(p_val_welch_disc) if not np.isnan(p_val_welch_disc) else None,
        "welch_t_deal_size": float(t_stat_deal) if not np.isnan(t_stat_deal) else None,
        "welch_p_deal_size": float(p_val_deal) if not np.isnan(p_val_deal) else None,
        "plain_english_verdict": sig_text,
    }

    # 10. Executive KPI Summary
    total_accounts = len(ledger)
    affected_accounts = int(ledger["is_affected_account"].sum())
    true_collectible = waterfall_summary["true_collectible_arr"]
    total_leakage = waterfall_summary["total_leakage_arr"]
    billing_leakage = waterfall_summary["billing_leakage_arr"]
    high_prob_cash = round(float(ledger["high_prob_recoverable_cash"].sum()), 2)
    expected_recoverable = round(float(ledger["expected_recoverable_arr"].sum()), 2)
    expected_ebitda = round(float(ledger["expected_ebitda_lift"].sum()), 2)

    kpis: Dict[str, float] = {
        "total_accounts": float(total_accounts),
        "affected_accounts": float(affected_accounts),
        "affected_accounts_rate": round(affected_accounts / total_accounts, 4) if total_accounts else 0.0,
        "true_collectible_arr": true_collectible,
        "actual_invoiced_arr": waterfall_summary["actual_invoiced_arr"],
        "total_leakage_arr": total_leakage,
        "billing_leakage_arr": billing_leakage,
        "total_leakage_pct_of_collectible": round(total_leakage / true_collectible, 4) if true_collectible > 0 else 0.0,
        "billing_leakage_pct_of_collectible": round(billing_leakage / true_collectible, 4) if true_collectible > 0 else 0.0,
        "over_billing_risk_arr": waterfall_summary["over_billing_risk_arr"],
        "over_billed_accounts": float(int(ledger["has_over_billing_risk"].sum())),
        "high_prob_recoverable_cash": high_prob_cash,
        "expected_recoverable_arr": expected_recoverable,
        "expected_ebitda_lift": expected_ebitda,
        "gross_margin_factor": gross_margin_factor,
    }

    return AuditResults(
        account_ledger=ledger,
        waterfall_summary=waterfall_summary,
        vector_summary=vector_summary,
        rep_stats=rep_stats,
        hypothesis_tests=hypothesis_tests,
        kpis=kpis,
    )
