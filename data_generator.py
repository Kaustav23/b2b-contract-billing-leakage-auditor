"""
data_generator.py
=================
Deterministic relational dataset generator (Seed = 42) producing 4 normalized,
referentially intact B2B RevOps tables across 250 anonymized enterprise accounts
(ACC-1001 to ACC-1250) and 15 sales reps (REP-01 to REP-15) over 8 quarters
(2024-Q1 through 2025-Q4), plus a strict schema validator for custom CSV/Excel uploads.

Labeling Mandate:
This built-in dataset is a "Research-Calibrated Parametric Simulation
(Deterministic Seed = 42)". Zero real company names or fabricated corporate
records are used.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from research_benchmarks import REQUIRED_SCHEMAS, SIMULATION_PARAMS


@dataclass
class RelationalDataset:
    """Container for the 4 referentially intact RevOps audit tables."""

    crm_quotes: pd.DataFrame
    signed_contracts: pd.DataFrame
    billing_invoices: pd.DataFrame
    product_usage_logs: pd.DataFrame
    dataset_label: str = "Research-Calibrated Parametric Simulation (Deterministic Seed = 42)"


def validate_uploaded_tables(
    tables: Dict[str, pd.DataFrame],
) -> Tuple[bool, List[str]]:
    """
    Validate user-uploaded CSV/Excel tables against the required 4-table
    relational schema and check referential integrity.

    Returns
    -------
    (is_valid, messages) : Tuple[bool, List[str]]
        `is_valid` is True iff all required tables, columns, and key links pass.
    """
    errors: List[str] = []

    for table_name, required_cols in REQUIRED_SCHEMAS.items():
        if table_name not in tables or tables[table_name] is None:
            errors.append(f"Missing required table: '{table_name}'.")
            continue

        df = tables[table_name]
        if df.empty:
            errors.append(f"Table '{table_name}' is empty (0 rows).")
            continue

        missing_cols = [c for c in required_cols if c not in df.columns]
        if missing_cols:
            errors.append(
                f"Table '{table_name}' is missing required columns: {', '.join(missing_cols)}."
            )

    if errors:
        return False, errors

    # Check referential integrity across foreign keys
    quotes = tables["crm_quotes"]
    contracts = tables["signed_contracts"]
    invoices = tables["billing_invoices"]
    usage = tables["product_usage_logs"]

    quote_ids = set(quotes["quote_id"].astype(str))
    contract_quote_ids = set(contracts["quote_id"].astype(str))
    orphan_quotes = contract_quote_ids - quote_ids
    if orphan_quotes:
        errors.append(
            f"Referential integrity violation: {len(orphan_quotes)} contract(s) reference unknown quote_id(s)."
        )

    contract_ids = set(contracts["contract_id"].astype(str))
    invoice_contract_ids = set(invoices["contract_id"].astype(str))
    orphan_contracts = invoice_contract_ids - contract_ids
    if orphan_contracts:
        errors.append(
            f"Referential integrity violation: {len(orphan_contracts)} invoice(s) reference unknown contract_id(s)."
        )

    account_ids = set(contracts["account_id"].astype(str))
    usage_account_ids = set(usage["account_id"].astype(str))
    orphan_usage = usage_account_ids - account_ids
    if orphan_usage:
        errors.append(
            f"Referential integrity violation: {len(orphan_usage)} usage log account_id(s) not found in signed_contracts."
        )

    # Numeric sanity checks
    if (quotes["list_unit_price"] <= 0).any():
        errors.append("crm_quotes contains non-positive list_unit_price values.")
    if (quotes["seat_count"] <= 0).any():
        errors.append("crm_quotes contains non-positive seat_count values.")
    if (contracts["contracted_seats"] <= 0).any():
        errors.append("signed_contracts contains non-positive contracted_seats values.")

    return len(errors) == 0, errors


def generate_simulated_dataset(seed: int = SIMULATION_PARAMS["SEED"]) -> RelationalDataset:
    """
    Generate a deterministic, research-calibrated 4-table B2B RevOps dataset.

    All 250 accounts run across 8 quarters (2024-01-01 to 2025-12-31):
      - Year 1 (2024): Base contract year (Q1–Q4 2024).
      - Year 2 (2025): Post-anniversary year (Q1–Q4 2025) where contractual
        annual price escalators take effect and the active ARR audit runs.
    """
    rng = np.random.default_rng(seed)

    n_accounts: int = SIMULATION_PARAMS["N_ACCOUNTS"]
    n_reps: int = SIMULATION_PARAMS["N_REPS"]
    tiers_cfg: Dict = SIMULATION_PARAMS["PRODUCT_TIERS"]
    tier_names = list(tiers_cfg.keys())
    tier_weights = [tiers_cfg[t]["weight"] for t in tier_names]
    regions = SIMULATION_PARAMS["REGIONS"]
    region_weights = SIMULATION_PARAMS["REGION_WEIGHTS"]
    freqs = SIMULATION_PARAMS["BILLING_FREQUENCIES"]
    freq_weights = SIMULATION_PARAMS["BILLING_FREQ_WEIGHTS"]
    high_discount_reps = set(SIMULATION_PARAMS["HIGH_DISCOUNT_REPS"])
    v_probs = SIMULATION_PARAMS["VECTOR_PROBABILITIES"]

    rep_ids = [f"REP-{i:02d}" for i in range(1, n_reps + 1)]
    account_ids = [f"ACC-{1001 + i}" for i in range(n_accounts)]

    quote_rows: List[Dict] = []
    contract_rows: List[Dict] = []
    invoice_rows: List[Dict] = []
    usage_rows: List[Dict] = []

    invoice_seq = 1
    usage_seq = 1

    # Audit period: 24 months (2024-01 through 2025-12)
    all_months = pd.date_range("2024-01-01", periods=24, freq="MS")

    for idx, acc_id in enumerate(account_ids):
        quote_id = f"QTE-{2001 + idx}"
        contract_id = f"CTR-{3001 + idx}"
        rep_id = str(rng.choice(rep_ids))
        tier = str(rng.choice(tier_names, p=tier_weights))
        region = str(rng.choice(regions, p=region_weights))
        billing_freq = str(rng.choice(freqs, p=freq_weights))

        t_cfg = tiers_cfg[tier]
        list_price = float(t_cfg["list_unit_price"])
        policy_max_disc = float(t_cfg["policy_max_discount_pct"])
        seat_count = int(rng.integers(t_cfg["seat_min"], t_cfg["seat_max"] + 1))
        included_api_quota = int(t_cfg["included_api_quota"])
        overage_rate = float(t_cfg["overage_rate_per_1k"])
        credit_cap = float(t_cfg["credit_cap_annual"])

        # --- Vector 1: Unauthorized Discount Overrun ---
        is_high_disc_rep = rep_id in high_discount_reps
        overrun_prob = (
            v_probs["discount_overrun_high_rep"]
            if is_high_disc_rep
            else v_probs["discount_overrun_normal_rep"]
        )
        has_discount_overrun = bool(rng.random() < overrun_prob)

        if has_discount_overrun:
            # Stacked 3% to 9.5% above policy floor without Deal-Desk approval
            extra_disc = float(np.round(rng.uniform(0.03, 0.095), 4))
            approved_disc = round(min(policy_max_disc + extra_disc, 0.42), 4)
        else:
            # Compliant with Deal-Desk floor
            approved_disc = float(np.round(rng.uniform(0.04, policy_max_disc), 4))

        contracted_unit_price = round(list_price * (1.0 - approved_disc), 4)
        quoted_annual_value = round(seat_count * contracted_unit_price, 2)

        # Quote signed in Dec 2023; Contract runs 2024-01-01 to 2025-12-31 (8 quarters)
        quote_day_offset = int(rng.integers(1, 25))
        quote_date = pd.Timestamp("2023-12-01") + pd.Timedelta(days=quote_day_offset)
        contract_start = pd.Timestamp("2024-01-01")
        contract_end = pd.Timestamp("2025-12-31")
        escalator_effective_date = pd.Timestamp("2025-01-01")
        annual_escalator_pct = float(rng.choice([0.05, 0.06, 0.07, 0.08], p=[0.35, 0.30, 0.25, 0.10]))

        quote_rows.append(
            {
                "quote_id": quote_id,
                "account_id": acc_id,
                "rep_id": rep_id,
                "region": region,
                "product_tier": tier,
                "seat_count": seat_count,
                "list_unit_price": list_price,
                "approved_discount_pct": approved_disc,
                "policy_max_discount_pct": policy_max_disc,
                "quoted_annual_value": quoted_annual_value,
                "quote_date": quote_date.strftime("%Y-%m-%d"),
            }
        )

        contract_rows.append(
            {
                "contract_id": contract_id,
                "quote_id": quote_id,
                "account_id": acc_id,
                "contract_start_date": contract_start.strftime("%Y-%m-%d"),
                "contract_end_date": contract_end.strftime("%Y-%m-%d"),
                "billing_frequency": billing_freq,
                "contracted_seats": seat_count,
                "contracted_unit_price": contracted_unit_price,
                "annual_escalator_pct": annual_escalator_pct,
                "escalator_effective_date": escalator_effective_date.strftime("%Y-%m-%d"),
                "included_api_quota": included_api_quota,
                "overage_rate_per_1k_calls": overage_rate,
                "post_deal_credit_cap": credit_cap,
            }
        )

        # --- Determine Vectors 2, 3, 4 & Over-Billing Flags for Year 2 ---
        has_missed_escalator = bool(rng.random() < v_probs["missed_escalator"])
        has_proration_or_credit_bug = bool(rng.random() < v_probs["proration_or_credit_bug"])
        has_unbilled_overage = bool(rng.random() < v_probs["unbilled_usage_overage"])
        # Over-billing only on accounts without under-billing bugs so signals stay clean
        has_over_billing = (
            (not has_missed_escalator)
            and (not has_proration_or_credit_bug)
            and (not has_unbilled_overage)
            and bool(rng.random() < v_probs["over_billing_error"])
        )

        # Account payment health profile
        acct_payment_status = str(rng.choice(["Paid", "Pending", "Disputed"], p=[0.78, 0.16, 0.06]))

        # --- Generate 24 Monthly Product Usage Logs ---
        monthly_true_overage: Dict[str, float] = {}
        # If account has unbilled overage, pick whether it's API overage, seat overage, or both
        overage_intensity = float(rng.uniform(0.18, 0.45)) if has_unbilled_overage else 0.0
        extra_seats_y2 = int(max(2, round(seat_count * rng.uniform(0.05, 0.14)))) if (has_unbilled_overage and rng.random() < 0.45) else 0

        for m_dt in all_months:
            m_str = m_dt.strftime("%Y-%m")
            is_y2 = m_dt >= escalator_effective_date

            if is_y2 and has_unbilled_overage:
                api_calls = int(round(included_api_quota * (1.0 + overage_intensity * rng.uniform(0.75, 1.25))))
                active_seats = seat_count + extra_seats_y2
            elif is_y2 and rng.random() < 0.12:
                # Legitimate overage that WILL be properly billed
                api_calls = int(round(included_api_quota * rng.uniform(1.06, 1.18)))
                active_seats = seat_count
            else:
                api_calls = int(round(included_api_quota * rng.uniform(0.55, 0.96)))
                active_seats = max(1, int(round(seat_count * rng.uniform(0.85, 1.0))))

            billable_overage_calls = max(0, api_calls - included_api_quota)
            api_overage_usd = (billable_overage_calls / 1000.0) * overage_rate
            eff_unit_price = contracted_unit_price * (1.0 + annual_escalator_pct) if is_y2 else contracted_unit_price
            seat_overage_usd = max(0, active_seats - seat_count) * (eff_unit_price / 12.0)
            monthly_true_overage[m_str] = round(api_overage_usd + seat_overage_usd, 2)

            usage_rows.append(
                {
                    "usage_id": f"USG-{usage_seq:06d}",
                    "account_id": acc_id,
                    "usage_month": m_str,
                    "active_seats_provisioned": active_seats,
                    "api_calls_consumed": api_calls,
                    "included_api_quota": included_api_quota,
                    "billable_overage_calls": billable_overage_calls,
                }
            )
            usage_seq += 1

        # --- Generate Billing Invoices across 8 Quarters (honoring billing_frequency) ---
        if billing_freq == "Annual":
            period_starts = [pd.Timestamp("2024-01-01"), pd.Timestamp("2025-01-01")]
            period_months = 12
        elif billing_freq == "Quarterly":
            period_starts = list(pd.date_range("2024-01-01", periods=8, freq="QS"))
            period_months = 3
        else:
            period_starts = list(all_months)
            period_months = 1

        period_fraction = period_months / 12.0

        # Pick one Year-2 invoice for a mid-cycle seat upgrade proration event if flagged
        y2_indices = [i for i, dt in enumerate(period_starts) if dt >= escalator_effective_date]
        proration_bug_idx = int(rng.choice(y2_indices)) if (has_proration_or_credit_bug and y2_indices) else -1
        # Split Vector 3 roughly 55% proration bug, 45% expired post-deal credit bug
        is_credit_bug_only = has_proration_or_credit_bug and (rng.random() < 0.45)

        for p_idx, p_start in enumerate(period_starts):
            p_end = (p_start + pd.DateOffset(months=period_months)) - pd.Timedelta(days=1)
            is_y2 = p_start >= escalator_effective_date

            # True usage overage in this billing period
            p_months_list = pd.date_range(p_start, periods=period_months, freq="MS")
            true_period_overage = round(
                sum(monthly_true_overage[m.strftime("%Y-%m")] for m in p_months_list), 2
            )

            # Escalator application
            if is_y2:
                escalator_applied = not has_missed_escalator
                true_unit_price = round(contracted_unit_price * (1.0 + annual_escalator_pct), 4)
                billed_unit_price = true_unit_price if escalator_applied else contracted_unit_price
            else:
                escalator_applied = False
                true_unit_price = contracted_unit_price
                billed_unit_price = contracted_unit_price

            # Proration & Service Credits
            expected_proration = 1.0
            billed_proration = 1.0
            service_credits = 0.0

            if is_y2 and has_proration_or_credit_bug:
                if is_credit_bug_only:
                    # Expired onboarding credit accidentally left active in Year 2
                    service_credits = round((credit_cap * rng.uniform(1.25, 1.85)) * period_fraction, 2)
                elif p_idx == proration_bug_idx:
                    # Mid-cycle seat upgrade under-prorated in spreadsheet
                    expected_proration = round(float(rng.uniform(1.08, 1.18)), 4)
                    billed_proration = round(float(rng.uniform(1.00, 1.03)), 4)
            elif is_y2 and has_over_billing and p_idx == y2_indices[0]:
                # Accidental over-proration (Over-Billing Risk)
                expected_proration = 1.0
                billed_proration = round(float(rng.uniform(1.04, 1.09)), 4)
            elif (not is_y2) and p_idx == 0 and rng.random() < 0.20:
                # Legitimate Year-1 Q1 onboarding credit within cap
                service_credits = round(credit_cap * rng.uniform(0.30, 0.80) * period_fraction, 2)

            # Overage billing
            if is_y2 and has_unbilled_overage:
                overage_billed = 0.0
            else:
                overage_billed = true_period_overage

            # Exact total_invoiced_amount formula
            base_billed = seat_count * billed_unit_price * period_fraction * billed_proration
            total_invoiced = round(max(0.0, base_billed + overage_billed - service_credits), 2)

            # Payment status: older invoices mostly Paid, latest Y2 invoices reflect account health
            if not is_y2:
                pay_status = "Paid"
            elif p_idx == len(period_starts) - 1:
                pay_status = acct_payment_status
            else:
                pay_status = "Paid" if rng.random() < 0.88 else acct_payment_status

            invoice_rows.append(
                {
                    "invoice_id": f"INV-{invoice_seq:06d}",
                    "contract_id": contract_id,
                    "account_id": acc_id,
                    "billing_period_start": p_start.strftime("%Y-%m-%d"),
                    "billing_period_end": p_end.strftime("%Y-%m-%d"),
                    "billed_seats": seat_count,
                    "billed_unit_price": round(billed_unit_price, 4),
                    "escalator_applied_flag": bool(escalator_applied),
                    "proration_factor_billed": billed_proration,
                    "expected_proration_factor": expected_proration,
                    "service_credits_deducted": service_credits,
                    "overage_amount_billed": overage_billed,
                    "total_invoiced_amount": total_invoiced,
                    "payment_status": pay_status,
                }
            )
            invoice_seq += 1

    return RelationalDataset(
        crm_quotes=pd.DataFrame(quote_rows),
        signed_contracts=pd.DataFrame(contract_rows),
        billing_invoices=pd.DataFrame(invoice_rows),
        product_usage_logs=pd.DataFrame(usage_rows),
    )
