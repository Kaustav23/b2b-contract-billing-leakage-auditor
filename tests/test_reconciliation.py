"""
tests/test_reconciliation.py
============================
Comprehensive pytest suite verifying:
  1. Deterministic seed reproducibility (Seed = 42)
  2. Relational schema & foreign-key validation (pass + failure modes)
  3. Zero fabricated corporate brand names
  4. Exact Price Waterfall Conservation Identities (per-account & aggregate)
  5. Zero negative leakage artifacts & Over-Billing Risk separation
  6. Recovery probability bounds & Expected EBITDA flow-through identity
  7. Empirical benchmark calibration (EY 1%–5% & MGI ~42%)
  8. SciPy hypothesis testing validity
  9. Verdict engine & 12-month EBITDA simulator invariants
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Ensure repository root is importable whether invoked from root or tests/
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from data_generator import generate_simulated_dataset, validate_uploaded_tables
from research_benchmarks import SIMULATION_PARAMS
from verdict_engine import (
    build_open_leakage_backlog,
    build_rep_governance_scorecard,
    format_currency,
    generate_audit_notice_memo,
    simulate_12_month_ebitda_recovery,
)
from waterfall_reconciliation_engine import run_forensic_reconciliation


def test_deterministic_seed_reproducibility() -> None:
    """Running the generator twice with Seed=42 must yield byte-identical tables."""
    ds1 = generate_simulated_dataset(seed=42)
    ds2 = generate_simulated_dataset(seed=42)

    pd.testing.assert_frame_equal(ds1.crm_quotes, ds2.crm_quotes)
    pd.testing.assert_frame_equal(ds1.signed_contracts, ds2.signed_contracts)
    pd.testing.assert_frame_equal(ds1.billing_invoices, ds2.billing_invoices)
    pd.testing.assert_frame_equal(ds1.product_usage_logs, ds2.product_usage_logs)


def test_relational_integrity_and_schema_validation() -> None:
    """Built-in dataset must pass validation; broken schemas must fail cleanly."""
    ds = generate_simulated_dataset(seed=42)
    valid, errors = validate_uploaded_tables(
        {
            "crm_quotes": ds.crm_quotes,
            "signed_contracts": ds.signed_contracts,
            "billing_invoices": ds.billing_invoices,
            "product_usage_logs": ds.product_usage_logs,
        }
    )
    assert valid is True, f"Expected valid dataset, got errors: {errors}"
    assert errors == []

    # Missing required column must fail
    bad_quotes = ds.crm_quotes.drop(columns=["policy_max_discount_pct"])
    valid_bad, errors_bad = validate_uploaded_tables(
        {
            "crm_quotes": bad_quotes,
            "signed_contracts": ds.signed_contracts,
            "billing_invoices": ds.billing_invoices,
            "product_usage_logs": ds.product_usage_logs,
        }
    )
    assert valid_bad is False
    assert any("policy_max_discount_pct" in e for e in errors_bad)

    # Orphan foreign key must fail
    bad_contracts = ds.signed_contracts.copy()
    bad_contracts.loc[0, "quote_id"] = "QTE-INVALID-9999"
    valid_fk, errors_fk = validate_uploaded_tables(
        {
            "crm_quotes": ds.crm_quotes,
            "signed_contracts": bad_contracts,
            "billing_invoices": ds.billing_invoices,
            "product_usage_logs": ds.product_usage_logs,
        }
    )
    assert valid_fk is False
    assert any("Referential integrity violation" in e for e in errors_fk)


def test_zero_fabricated_corporate_names() -> None:
    """Verify strictly anonymized Account IDs (ACC-1001..ACC-1250) and Rep IDs (REP-01..REP-15)."""
    ds = generate_simulated_dataset(seed=42)
    assert len(ds.crm_quotes) == 250
    assert ds.crm_quotes["account_id"].str.match(r"^ACC-1\d{3}$").all()
    assert ds.crm_quotes["rep_id"].str.match(r"^REP-\d{2}$").all()

    forbidden = ["acme", "globex", "initech", "umbrella", "cyberdyne"]
    joined_text = ds.crm_quotes.to_string().lower()
    for term in forbidden:
        assert term not in joined_text, f"Forbidden synthetic brand name detected: {term}"


def test_price_waterfall_conservation_identities() -> None:
    """Every accounting conservation identity must hold at account level and in aggregate."""
    ds = generate_simulated_dataset(seed=42)
    audit = run_forensic_reconciliation(ds)
    df = audit.account_ledger
    wf = audit.waterfall_summary

    # Identity 1: Gross List ARR - Policy-Approved Discounts == Target Contracted ARR
    assert np.allclose(
        df["gross_list_arr"] - df["policy_approved_discounts"],
        df["target_contracted_arr"],
        atol=0.02,
    )
    assert np.isclose(
        wf["gross_list_arr"] - wf["policy_approved_discounts"],
        wf["target_contracted_arr"],
        atol=1.0,
    )

    # Identity 2: Target Contracted ARR - Unauthorized Discount Overrun == Net Signed Contract ARR
    assert np.allclose(
        df["target_contracted_arr"] - df["vector_1_discount_overrun"],
        df["net_signed_contract_arr"],
        atol=0.02,
    )
    assert np.isclose(
        wf["target_contracted_arr"] - wf["unauthorized_discount_overrun"],
        wf["net_signed_contract_arr"],
        atol=1.0,
    )

    # Identity 3: True Collectible ARR formula
    expected_collectible = (
        df["net_signed_contract_arr"]
        + df["contracted_escalator_uplift"]
        + df["true_prorated_upgrades"]
        + df["true_usage_overages"]
        - df["valid_credits"]
    )
    assert np.allclose(df["true_collectible_arr"], expected_collectible, atol=0.02)

    # Identity 4: Total Revenue Leakage = Vector 1 + Billing Leakage
    assert np.allclose(
        df["total_leakage_arr"],
        df["vector_1_discount_overrun"] + df["billing_leakage_arr"],
        atol=0.02,
    )


def test_zero_negative_leakage_and_overbilling_separation() -> None:
    """Leakage and over-billing risk must be strictly non-negative and mutually exclusive per account."""
    ds = generate_simulated_dataset(seed=42)
    audit = run_forensic_reconciliation(ds)
    df = audit.account_ledger

    for col in [
        "vector_1_discount_overrun",
        "vector_2_missed_escalator",
        "vector_3_proration_credit",
        "vector_4_unbilled_overage",
        "billing_leakage_arr",
        "over_billing_risk_arr",
        "total_leakage_arr",
        "expected_recoverable_arr",
        "expected_ebitda_lift",
    ]:
        assert (df[col] >= 0.0).all(), f"Negative artifact detected in {col}"

    # Mutual exclusivity: no account can simultaneously have billing leakage and over-billing risk
    both = (df["billing_leakage_arr"] > 0) & (df["over_billing_risk_arr"] > 0)
    assert not both.any(), "Billing leakage and over-billing risk must never overlap on the same account"
    assert audit.kpis["over_billed_accounts"] > 0, "Expected separate over-billing risk accounts to be tracked"


def test_recovery_probability_and_ebitda_identity() -> None:
    """Recovery probability must lie in [0, 1] and EBITDA lift must match margin factor."""
    ds = generate_simulated_dataset(seed=42)
    margin = 0.82
    audit = run_forensic_reconciliation(ds, gross_margin_factor=margin)
    df = audit.account_ledger

    assert (df["recovery_probability"] >= 0.0).all()
    assert (df["recovery_probability"] <= 1.0).all()
    assert np.allclose(
        df["expected_ebitda_lift"],
        df["expected_recoverable_arr"] * margin,
        atol=0.05,
    )


def test_benchmark_calibration_bounds() -> None:
    """Aggregate leakage and affected-account incidence must align with EY (1%–5%) & MGI (~42%)."""
    ds = generate_simulated_dataset(seed=42)
    audit = run_forensic_reconciliation(ds)
    kpis = audit.kpis

    assert 0.015 <= kpis["total_leakage_pct_of_collectible"] <= 0.055, (
        f"Leakage rate {kpis['total_leakage_pct_of_collectible']:.4f} outside EY 1%–5% band"
    )
    assert 0.34 <= kpis["affected_accounts_rate"] <= 0.49, (
        f"Affected accounts rate {kpis['affected_accounts_rate']:.4f} far from MGI 42% benchmark"
    )


def test_scipy_hypothesis_tests_and_verdict_engine() -> None:
    """Verify SciPy p-values, backlog ranking, scorecard grading, memo generation, and 12-mo simulator."""
    ds = generate_simulated_dataset(seed=42)
    audit = run_forensic_reconciliation(ds)
    ht = audit.hypothesis_tests

    assert ht["welch_p_leakage"] is not None and 0.0 <= ht["welch_p_leakage"] <= 1.0
    assert ht["mwu_p_leakage"] is not None and 0.0 <= ht["mwu_p_leakage"] <= 1.0
    assert ht["welch_p_leakage"] < 0.05, "Expected statistically significant leakage lift on overridden quotes"

    backlog = build_open_leakage_backlog(audit.account_ledger)
    assert not backlog.empty
    assert backlog["expected_recoverable_arr"].is_monotonic_decreasing

    scorecard = build_rep_governance_scorecard(audit.rep_stats)
    assert set(scorecard["governance_status"]).issubset({"Compliant", "Watchlist", "Action Required"})

    memo = generate_audit_notice_memo(backlog.iloc[0], currency_mode="USD ($)")
    assert backlog.iloc[0]["account_id"] in memo
    assert "ASC 606" in memo

    assert format_currency(1_500_000, "USD ($)", compact=True) == "$1.50M"
    assert "₹" in format_currency(1_500_000, "INR (₹)", compact=True)

    sim_df = simulate_12_month_ebitda_recovery(
        audit.waterfall_summary,
        escalator_fix_pct=85,
        usage_sync_pct=75,
        discount_guardrail_pct=65,
        gross_margin_factor=SIMULATION_PARAMS["DEFAULT_SAAS_GROSS_MARGIN"],
    )
    assert len(sim_df) == 12
    assert sim_df["cumulative_ebitda_lift"].is_monotonic_increasing
    assert sim_df["cumulative_ebitda_lift"].iloc[-1] > 0
