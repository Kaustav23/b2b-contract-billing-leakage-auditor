"""
verdict_engine.py
=================
Executive decision engine generating:
  1. Currency formatting helpers (USD $ and INR ₹)
  2. Ranked Open Leakage Backlog with plain-English remediation tags
  3. Sales Rep Discount Governance Scorecard
  4. Root-Cause Remediation Playbooks (Monday-morning executive action cards)
  5. Formal downloadable Audit & Retroactive Billing Notice memos (.md / .txt)
  6. 12-Month Cumulative EBITDA & Cash Flow Recovery Simulator
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from research_benchmarks import ASC606_VECTOR_RULES, SIMULATION_PARAMS


def format_currency(
    amount_usd: float,
    currency_mode: str = "USD ($)",
    compact: bool = False,
) -> str:
    """Format a USD-denominated figure into USD ($) or INR (₹)."""
    is_inr = "INR" in currency_mode
    rate = SIMULATION_PARAMS["USD_TO_INR_RATE"] if is_inr else 1.0
    val = float(amount_usd) * rate
    sign = "-" if val < 0 else ""
    abs_val = abs(val)

    if is_inr:
        if compact:
            if abs_val >= 1e7:
                return f"{sign}₹{abs_val / 1e7:,.2f} Cr"
            if abs_val >= 1e5:
                return f"{sign}₹{abs_val / 1e5:,.2f} L"
            if abs_val >= 1e3:
                return f"{sign}₹{abs_val / 1e3:,.1f}K"
        return f"{sign}₹{abs_val:,.0f}"
    else:
        if compact:
            if abs_val >= 1e6:
                return f"{sign}${abs_val / 1e6:,.2f}M"
            if abs_val >= 1e3:
                return f"{sign}${abs_val / 1e3:,.1f}K"
        return f"{sign}${abs_val:,.0f}"


def _recommended_action_tag(row: pd.Series) -> str:
    """Assign a plain-English Monday-morning action tag per affected account."""
    vec = str(row["primary_leak_vector"])
    if "Escalator" in vec:
        return "Issue Retroactive Escalator True-Up & Fix Billing Rate"
    if "Proration" in vec:
        return "Correct Proration / Terminate Expired Credit Cap"
    if "Overage" in vec:
        return "Sync Telemetry Metering & Send Usage True-Up"
    if "Discount" in vec:
        return "Flag Deal-Desk Audit & Reset Price Floor at Renewal"
    return "No Action Required"


def build_open_leakage_backlog(
    ledger: pd.DataFrame,
    min_recovery_prob: float = 0.0,
) -> pd.DataFrame:
    """
    Build a prioritized, searchable Open Leakage Backlog ranked by
    `expected_recoverable_arr` descending.
    """
    affected = ledger[
        (ledger["total_leakage_arr"] > 1.0)
        & (ledger["recovery_probability"] >= min_recovery_prob)
    ].copy()

    if affected.empty:
        return affected

    affected["recommended_action"] = affected.apply(_recommended_action_tag, axis=1)
    affected = affected.sort_values(
        ["expected_recoverable_arr", "total_leakage_arr"], ascending=[False, False]
    ).reset_index(drop=True)
    affected.insert(0, "priority_rank", np.arange(1, len(affected) + 1))
    return affected


def build_rep_governance_scorecard(rep_stats: pd.DataFrame) -> pd.DataFrame:
    """
    Grade each Sales Rep's discount governance posture and attach a concrete
    sales-leadership action.
    """
    df = rep_stats.copy()

    def _grade(row: pd.Series) -> str:
        if row["override_rate"] >= 0.30 or row["unauthorized_overrun_arr"] >= 20_000:
            return "Action Required"
        if row["override_rate"] >= 0.15 or row["unauthorized_overrun_arr"] >= 8_000:
            return "Watchlist"
        return "Compliant"

    def _next_step(status: str) -> str:
        if status == "Action Required":
            return "Enforce hard CPQ approval lock; CFO review on all >policy quotes."
        if status == "Watchlist":
            return "Quarterly Deal-Desk coaching on discount stacking vs. deal size."
        return "Maintain standard Deal-Desk workflow."

    df["governance_status"] = df.apply(_grade, axis=1)
    df["recommended_governance_action"] = df["governance_status"].map(_next_step)
    return df


def build_remediation_playbooks(
    vector_summary: pd.DataFrame,
    kpis: Dict[str, float],
    currency_mode: str = "USD ($)",
) -> List[Dict[str, str]]:
    """
    Generate ranked Monday-morning executive action cards ordered by expected
    recoverable cash impact.
    """
    playbooks: List[Dict[str, str]] = []
    ordered = vector_summary.sort_values("expected_recoverable", ascending=False)

    owners_map = {
        "Vector 2: Missed Annual Price Escalator": ("Billing Ops & RevOps", "0–30 Days"),
        "Vector 3: Proration & Expired Credit Bugs": ("Billing Ops & Finance", "0–45 Days"),
        "Vector 4: Unbilled Metered Usage Overages": ("RevOps & Product Eng", "30–60 Days"),
        "Vector 1: Unauthorized Discount Overrun": ("VP Sales & Deal Desk", "Next Renewal Cycle"),
    }

    for rank, (_, row) in enumerate(ordered.iterrows(), start=1):
        vec = str(row["leak_vector"])
        amt = float(row["leakage_amount"])
        rec = float(row["expected_recoverable"])
        cnt = int(row["affected_accounts"])
        if amt <= 0:
            continue

        rule = ASC606_VECTOR_RULES.get(vec, {})
        owner, timeline = owners_map.get(vec, ("RevOps", "30–60 Days"))
        playbooks.append(
            {
                "priority": f"Priority #{rank}",
                "vector": vec,
                "plain_english": rule.get("plain_english", ""),
                "leakage_formatted": format_currency(amt, currency_mode, compact=True),
                "recoverable_formatted": format_currency(rec, currency_mode, compact=True),
                "affected_accounts": str(cnt),
                "owner": owner,
                "timeline": timeline,
                "asc606_ref": rule.get("standard_ref", ""),
            }
        )

    return playbooks


def generate_audit_notice_memo(
    account_row: pd.Series,
    currency_mode: str = "USD ($)",
    audit_date: str = "2026-01-15",
) -> str:
    """
    Generate a formal, downloadable Contract-to-Billing Audit & Retroactive
    Billing Notice memo for a specific account (zero fabricated brand names).
    """
    acc_id = str(account_row["account_id"])
    ctr_id = str(account_row["contract_id"])
    qte_id = str(account_row["quote_id"])
    rep_id = str(account_row["rep_id"])
    tier = str(account_row["product_tier"])
    region = str(account_row["region"])
    primary_vec = str(account_row["primary_leak_vector"])
    rule = ASC606_VECTOR_RULES.get(primary_vec, {})

    fmt = lambda v: format_currency(float(v), currency_mode, compact=False)

    memo = f"""# FORMAL CONTRACT-TO-BILLING AUDIT & RECONCILIATION NOTICE
**Audit Reference Date:** {audit_date}
**Account ID:** {acc_id}  |  **Contract ID:** {ctr_id}  |  **Quote ID:** {qte_id}
**Assigned Sales Rep:** {rep_id}  |  **Product Tier:** {tier}  |  **Region:** {region}
**Primary Discrepancy Classification:** {primary_vec}
**Accounting Standard Reference:** {rule.get('standard_ref', 'FASB ASC 606 / IASB IFRS 15')}

---

## 1. Executive Summary
A line-by-line contract-to-billing reconciliation for Account **{acc_id}** identified a total annual revenue discrepancy of **{fmt(account_row['total_leakage_arr'])}**, of which **{fmt(account_row['billing_leakage_arr'])}** reflects post-signature billing under-invoicing and **{fmt(account_row['vector_1_discount_overrun'])}** reflects an unauthorized pre-signature discount overrun above the policy floor.

- **Estimated Recovery Probability:** {account_row['recovery_probability'] * 100:.1f}%
- **Expected Recoverable Value:** {fmt(account_row['expected_recoverable_arr'])}
- **Direct EBITDA Profit Impact (at active margin):** {fmt(account_row['expected_ebitda_lift'])}
- **Latest Invoice Payment Health:** {account_row['latest_payment_status']}

## 2. Side-by-Side Contract vs. Billing Reconciliation
| Financial Component | Audited Amount ({currency_mode}) |
|---|---:|
| Gross List ARR ({int(account_row['contracted_seats'])} seats @ {fmt(account_row['list_unit_price'])}/seat) | {fmt(account_row['gross_list_arr'])} |
| Less: Policy-Approved Discounts (Cap: {account_row['policy_max_discount_pct']*100:.1f}%) | -{fmt(account_row['policy_approved_discounts'])} |
| **Target Contracted ARR** | **{fmt(account_row['target_contracted_arr'])}** |
| Less: Unauthorized Discount Overrun (Actual Disc: {account_row['approved_discount_pct']*100:.1f}%) | -{fmt(account_row['vector_1_discount_overrun'])} |
| **Net Signed Contract ARR** | **{fmt(account_row['net_signed_contract_arr'])}** |
| Plus: Contracted Annual Escalator ({account_row['annual_escalator_pct']*100:.1f}% effective {account_row['escalator_effective_date']}) | +{fmt(account_row['contracted_escalator_uplift'])} |
| Plus: True Prorated Mid-Cycle Upgrades | +{fmt(account_row['true_prorated_upgrades'])} |
| Plus: True Metered Usage Overages ({int(account_row['total_billable_overage_calls']):,} excess API calls; peak {int(account_row['max_active_seats'])} seats) | +{fmt(account_row['true_usage_overages'])} |
| **True Collectible ARR** | **{fmt(account_row['true_collectible_arr'])}** |
| **Actual Invoiced ARR** | **{fmt(account_row['actual_invoiced_arr'])}** |
| **Net Post-Signature Billing Leakage** | **{fmt(account_row['billing_leakage_arr'])}** |

## 3. Itemized Forensic Breakdown by Vector
1. **Vector 1 — Unauthorized Discount Overrun:** {fmt(account_row['vector_1_discount_overrun'])}
2. **Vector 2 — Missed Annual Price Escalator:** {fmt(account_row['vector_2_missed_escalator'])}
3. **Vector 3 — Proration & Expired Credit Bugs:** {fmt(account_row['vector_3_proration_credit'])}
4. **Vector 4 — Unbilled Metered Usage Overages:** {fmt(account_row['vector_4_unbilled_overage'])}

## 4. Recommended Remediation & Governance Steps
- **Immediate Billing Action:** {_recommended_action_tag(account_row)}.
- **Plain-English Root Cause:** {rule.get('plain_english', 'Contract terms and billing schedule drifted out of sync.')}
- **ASC 606 / IFRS 15 Guidance:** {rule.get('audit_implication', 'Reconcile billing schedule against enforceable contract obligations.')}

---
*Generated by the B2B Contract-to-Billing Revenue Leakage & Discount Waterfall Auditor. Verify all underlying signed order forms and telemetry logs with Finance & Legal prior to issuing external customer notices.*
"""
    return memo.strip() + "\n"


def simulate_12_month_ebitda_recovery(
    waterfall_summary: Dict[str, float],
    escalator_fix_pct: float,
    usage_sync_pct: float,
    discount_guardrail_pct: float,
    gross_margin_factor: float = SIMULATION_PARAMS["DEFAULT_SAAS_GROSS_MARGIN"],
) -> pd.DataFrame:
    """
    Simulate 12-month monthly and cumulative Cash Flow & EBITDA recovery
    under three operational remediation levers.

    Ramp schedules [Operational Model Parameter]:
      - Escalator automation & proration fixes realize quickly (Months 1–3 ramp).
      - Usage metering telemetry sync ramps over Months 2–5.
      - Deal-Desk discount floor guardrails realize linearly as cohorts renew (Months 3–12).
    """
    esc_and_pro_pool = (
        waterfall_summary["missed_escalator_leak"]
        + waterfall_summary["proration_credit_leak"]
    )
    usage_pool = waterfall_summary["unbilled_usage_overage_leak"]
    discount_pool = waterfall_summary["unauthorized_discount_overrun"]

    months = np.arange(1, 13)
    # Monthly realization ramp weights [Operational Model Parameter]
    esc_ramp = np.array([0.40, 0.75, 0.95, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    usage_ramp = np.array([0.10, 0.35, 0.65, 0.90, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0])
    disc_ramp = np.array([0.0, 0.0, 0.15, 0.30, 0.45, 0.60, 0.70, 0.80, 0.88, 0.94, 0.98, 1.0])

    monthly_esc = (esc_and_pro_pool / 12.0) * (escalator_fix_pct / 100.0) * esc_ramp
    monthly_usage = (usage_pool / 12.0) * (usage_sync_pct / 100.0) * usage_ramp
    monthly_disc = (discount_pool / 12.0) * (discount_guardrail_pct / 100.0) * disc_ramp

    monthly_cash = np.round(monthly_esc + monthly_usage + monthly_disc, 2)
    monthly_ebitda = np.round(monthly_cash * gross_margin_factor, 2)

    return pd.DataFrame(
        {
            "month": months,
            "month_label": [f"Month {m}" for m in months],
            "escalator_proration_recovery": np.round(monthly_esc, 2),
            "usage_metering_recovery": np.round(monthly_usage, 2),
            "discount_guardrail_recovery": np.round(monthly_disc, 2),
            "monthly_cash_recovered": monthly_cash,
            "cumulative_cash_recovered": np.round(np.cumsum(monthly_cash), 2),
            "monthly_ebitda_lift": monthly_ebitda,
            "cumulative_ebitda_lift": np.round(np.cumsum(monthly_ebitda), 2),
        }
    )
