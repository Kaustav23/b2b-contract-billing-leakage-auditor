"""
research_benchmarks.py
======================
Centralized registry of verified empirical industry benchmarks, FASB ASC 606 /
IASB IFRS 15 accounting rules, plain-English RevOps glossary definitions, and
calibrated simulation parameters.

Zero hardcoded magic numbers are permitted in UI or engine files — all constants
and citations are governed from this single source of truth.
"""

from __future__ import annotations

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# 1. VERIFIED EMPIRICAL BENCHMARKS & ACCOUNTING STANDARDS
# ---------------------------------------------------------------------------
VERIFIED_BENCHMARKS: Dict[str, Dict[str, Any]] = {
    "EY_REVENUE_ASSURANCE": {
        "source": "EY (Ernst & Young) — Revenue Leakage & Assurance Benchmarks",
        "headline_stat": "1% to 5% of realized EBITDA / earned revenue lost annually",
        "detail": (
            "EY research estimates that organizations lose between 1% and 5% of "
            "realized EBITDA / earned revenue annually due to contract-to-billing "
            "disconnects, misconfigured pricing, data fragmentation, and manual "
            "invoicing gaps."
        ),
        "url": "https://purefacts.com/blog/revenue-leakage-has-become-a-top-priority-for-cfos-in-2025",
        "secondary_url": "https://www.forbes.com/councils/forbestechcouncil/2021/08/16/slow-the-drip-of-revenue-leakage-in-recurring-revenue/",
        "benchmark_low_pct": 0.01,
        "benchmark_high_pct": 0.05,
    },
    "MGI_RESEARCH": {
        "source": "MGI Research — State of Monetization & Agile Billing Benchmarks",
        "headline_stat": "42% of companies experience revenue leakage",
        "detail": (
            "MGI Research's State of Monetization survey found that 42% of "
            "organizations experience revenue leakage, 59% face customer friction "
            "from billing disputes, 39% report monetization challenges affecting "
            "financial reporting and audits, and 30% see billing issues directly "
            "impacting financial results."
        ),
        "url": "https://mgiresearch.com/research/state-of-monetization/",
        "affected_rate_benchmark": 0.42,
    },
    "WORLD_COMMERCE_CONTRACTING": {
        "source": "World Commerce & Contracting (WCC, formerly IACCM) — Contract Value Erosion",
        "headline_stat": "Up to 9.2% average contract value erosion (8.6% in Deloitte/WCC update)",
        "detail": (
            "World Commerce & Contracting (formerly IACCM) documented an average "
            "value erosion of 9.2% of contract value across the commercial lifecycle "
            "due to weak post-award obligation tracking, missed price escalators, "
            "and unmanaged scope/credit drift (updated to 8.6% in a joint "
            "Deloitte & WorldCC study)."
        ),
        "url": "https://www.deloitte.com/us/en/services/tax/articles/contract-management-lifecycle-insights.html",
        "secondary_url": "https://news.worldcc.com/news-from-worldcc/are-organizations-unlocking-their-full-financial-potential",
        "value_erosion_benchmark": 0.092,
    },
    "DELOITTE_PWC_PRICE_WATERFALL": {
        "source": "Deloitte & PwC — Commercial Pricing & Price Waterfall Frameworks",
        "headline_stat": "List Price -> Invoice Price -> Pocket Price margin decomposition",
        "detail": (
            "Commercial pricing waterfall methodology decomposes every dollar from "
            "List Price through on-invoice discounts, unauthorized discretionary "
            "stacking, and off-invoice credits/rebates down to realized Pocket Price. "
            "Because delivery and customer acquisition costs are already sunk, "
            "recovered pricing leakage flows directly to EBITDA."
        ),
        "url": "https://www.deloitte.com/ce/en/services/consulting/services/dynamic-pricing.html",
        "secondary_url": "https://conga.com/resources/blog/price-waterfall-analysis",
    },
    "ASC606_IFRS15": {
        "source": "FASB ASC 606 / IASB IFRS 15 — Revenue from Contracts with Customers",
        "headline_stat": "5-Step Revenue Recognition: Contract Modifications & Variable Consideration",
        "detail": (
            "Governs enforceable rights and obligations in B2B customer contracts, "
            "including transaction price determination, contract modifications "
            "(mid-cycle seat upgrades and proration), contractual price escalators, "
            "and variable consideration (metered usage overages and service credits)."
        ),
        "url": "https://storage.fasb.org/Comparison%20of%20Topic%20606%20and%20IFRS%2015.pdf",
        "secondary_url": "https://www.ifrs.org/issued-standards/list-of-standards/ifrs-15-revenue-from-contracts-with-customers/",
    },
}

# ---------------------------------------------------------------------------
# 2. ASC 606 / IFRS 15 MAPPING TO THE 4 FORENSIC LEAKAGE VECTORS
# ---------------------------------------------------------------------------
ASC606_VECTOR_RULES: Dict[str, Dict[str, str]] = {
    "Vector 1: Unauthorized Discount Overrun": {
        "short_name": "Unauthorized Discounts",
        "plain_english": "Sales reps gave bigger discounts than company policy allows without CFO/Deal-Desk sign-off.",
        "standard_ref": "FASB ASC 606-10-32-2 / IFRS 15.47 (Transaction Price & Concessions)",
        "audit_implication": (
            "Non-standard discounts stacked past policy floors reduce contractual "
            "transaction price permanently unless caught before booking or corrected "
            "at renewal via Deal-Desk guardrails."
        ),
        "reference_url": "https://storage.fasb.org/Comparison%20of%20Topic%20606%20and%20IFRS%2015.pdf",
    },
    "Vector 2: Missed Annual Price Escalator": {
        "short_name": "Missed Escalators",
        "plain_english": "Signed contracts included an automatic 5%–8% annual price increase, but billing forgot to apply it.",
        "standard_ref": "FASB ASC 606-10-25-12 / IFRS 15.20 (Enforceable Contractual Pricing Terms)",
        "audit_implication": (
            "When a multi-year contract specifies an anniversary CPI or fixed uplift, "
            "the vendor holds an enforceable right to bill the escalated rate; "
            "failure to update the billing schedule creates immediate, high-recovery leakage."
        ),
        "reference_url": "https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_2_scope_and__US/29contract_modificat_US.html",
    },
    "Vector 3: Proration & Expired Credit Bugs": {
        "short_name": "Proration & Credits",
        "plain_english": "Mid-quarter seat upgrades were miscalculated in spreadsheets, or one-time credits were never turned off.",
        "standard_ref": "FASB ASC 606-10-25-13 / IFRS 15.21 (Contract Modifications & Consideration Payable)",
        "audit_implication": (
            "Mid-cycle upgrades require accurate day-count proration aligned with "
            "prospective modification accounting, and promotional/onboarding credits "
            "must terminate strictly at their contractual cap."
        ),
        "reference_url": "https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_2_scope_and__US/29contract_modificat_US.html",
    },
    "Vector 4: Unbilled Metered Usage Overages": {
        "short_name": "Unbilled Overages",
        "plain_english": "Customers used more API calls or active seats than their plan allowed, but billing never charged for the overage.",
        "standard_ref": "FASB ASC 606-10-32-5 to 32-14 / IFRS 15.50–59 (Variable Consideration)",
        "audit_implication": (
            "Usage-based overages represent variable consideration earned as "
            "telemetry exceeds contractual entitlements. Disconnected usage pipelines "
            "leave earned revenue unbilled and unrecorded."
        ),
        "reference_url": "https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_4_determinin_US/43variable_considera_US.html",
    },
}

# ---------------------------------------------------------------------------
# 3. PLAIN-ENGLISH GLOSSARY (FOR NON-TECHNICAL VISITORS & EXECUTIVES)
# ---------------------------------------------------------------------------
PLAIN_ENGLISH_GLOSSARY: Dict[str, str] = {
    "Price Waterfall": (
        "A step-by-step chart showing how a product's original sticker price "
        "(List Price) shrinks through approved discounts, unauthorized rep discounts, "
        "missed price increases, and billing errors down to the actual cash collected."
    ),
    "ARR Leakage (Uncollected Earned Revenue)": (
        "Annual Recurring Revenue that a company legally earned under signed "
        "customer contracts or actual product usage, but accidentally failed to "
        "invoice due to manual handoffs or billing configuration gaps."
    ),
    "Escalator Clause": (
        "A standard sentence in multi-year B2B contracts stating that the price "
        "automatically increases by a fixed percentage (typically 5%–8%) each year "
        "on the contract anniversary to offset inflation and product upgrades."
    ),
    "Proration": (
        "Calculating the exact partial-period charge when a customer adds seats "
        "or upgrades plans partway through a billing quarter (for example, charging "
        "for 45 out of 90 days instead of 0 days or a rounded guess)."
    ),
    "EBITDA Flow-Through": (
        "The share of recovered revenue that drops straight into company profit. "
        "Because sales, marketing, and onboarding costs are already paid, fixing "
        "billing leaks delivers ~82%+ pure profit at $0 customer acquisition cost."
    ),
    "Pocket Price": (
        "The true net price a company actually keeps per seat after subtracting "
        "every on-invoice discount, off-invoice credit, and billing error."
    ),
    "Over-Billing Risk": (
        "Invoices where the company accidentally charged MORE than the signed "
        "contract allows. Tracked separately from leakage because over-billing "
        "triggers customer disputes, churn risk, and ASC 606 compliance refunds."
    ),
    "Recovery Probability Score": (
        "A 0%–100% likelihood score estimating how easily finance can collect a "
        "leaked dollar, weighted by contract enforceability (50%), invoice age "
        "(30%), and customer payment track record (20%)."
    ),
}

# ---------------------------------------------------------------------------
# 4. CALIBRATED SIMULATION & MODELING PARAMETERS
# ---------------------------------------------------------------------------
# Explicitly tagged as [Operational Model Parameter] where calibrated for the
# deterministic parametric simulation rather than directly quoted from a paper.
SIMULATION_PARAMS: Dict[str, Any] = {
    "SEED": 42,  # [Operational Model Parameter] Deterministic RNG seed
    "N_ACCOUNTS": 250,  # [Operational Model Parameter] ACC-1001 .. ACC-1250
    "N_REPS": 15,  # [Operational Model Parameter] REP-01 .. REP-15
    "N_QUARTERS": 8,  # [Operational Model Parameter] 2024-Q1 .. 2025-Q4 (24 months)
    "AUDIT_START_DATE": "2024-01-01",  # [Operational Model Parameter]
    "AUDIT_YEAR2_START": "2025-01-01",  # [Operational Model Parameter] Active 12-month ARR audit window
    "USD_TO_INR_RATE": 84.50,  # [Operational Model Parameter] Display FX conversion
    "DEFAULT_SAAS_GROSS_MARGIN": 0.82,  # [Operational Model Parameter] Typical B2B SaaS gross margin flow-through
    "REGIONS": ["North America", "Europe", "APAC", "India & MEA"],
    "REGION_WEIGHTS": [0.42, 0.26, 0.16, 0.16],  # [Operational Model Parameter]
    "BILLING_FREQUENCIES": ["Annual", "Quarterly", "Monthly"],
    "BILLING_FREQ_WEIGHTS": [0.38, 0.44, 0.18],  # [Operational Model Parameter]
    "PRODUCT_TIERS": {
        "Core Platform": {
            "weight": 0.40,
            "list_unit_price": 480.0,  # USD/seat/year [Operational Model Parameter]
            "policy_max_discount_pct": 0.15,  # [Operational Model Parameter]
            "seat_min": 20,
            "seat_max": 65,
            "included_api_quota": 50_000,  # calls/month [Operational Model Parameter]
            "overage_rate_per_1k": 3.50,  # USD per 1k extra calls [Operational Model Parameter]
            "credit_cap_annual": 1_200.0,  # [Operational Model Parameter]
        },
        "Growth Suite": {
            "weight": 0.36,
            "list_unit_price": 960.0,
            "policy_max_discount_pct": 0.20,
            "seat_min": 45,
            "seat_max": 140,
            "included_api_quota": 150_000,
            "overage_rate_per_1k": 2.75,
            "credit_cap_annual": 2_800.0,
        },
        "Enterprise Cloud": {
            "weight": 0.24,
            "list_unit_price": 1_680.0,
            "policy_max_discount_pct": 0.25,
            "seat_min": 90,
            "seat_max": 280,
            "included_api_quota": 450_000,
            "overage_rate_per_1k": 2.00,
            "credit_cap_annual": 6_000.0,
        },
    },
    # Reps with elevated discount-stacking behavior [Operational Model Parameter]
    "HIGH_DISCOUNT_REPS": ["REP-03", "REP-07", "REP-11", "REP-14"],
    # Calibrated anomaly injection rates targeting ~41% affected accounts & ~3.8% ARR leakage
    # aligned with EY (1%–5%) and MGI Research (42%) benchmarks [Operational Model Parameter]
    "VECTOR_PROBABILITIES": {
        "discount_overrun_high_rep": 0.44,
        "discount_overrun_normal_rep": 0.06,
        "missed_escalator": 0.17,
        "proration_or_credit_bug": 0.14,
        "unbilled_usage_overage": 0.15,
        "over_billing_error": 0.03,
    },
    # Recovery Probability Forensic Scoring Weights [Operational Model Parameter]
    "RECOVERY_WEIGHTS": {
        "enforceability": 0.50,
        "aging": 0.30,
        "payment_health": 0.20,
    },
    "ENFORCEABILITY_SCORES": {
        "Vector 2: Missed Annual Price Escalator": 0.92,
        "Vector 3: Proration & Expired Credit Bugs": 0.85,
        "Vector 4: Unbilled Metered Usage Overages": 0.72,
        "Vector 1: Unauthorized Discount Overrun": 0.35,  # Prospective renewal fix rather than retro clawback
    },
    "AGING_SCORES": {
        "under_90_days": 0.95,
        "90_to_180_days": 0.72,
        "over_180_days": 0.40,
    },
    "PAYMENT_HEALTH_SCORES": {
        "Paid": 0.95,
        "Pending": 0.70,
        "Disputed": 0.35,
    },
}

# ---------------------------------------------------------------------------
# 5. REQUIRED RELATIONAL SCHEMAS FOR CSV / EXCEL UPLOAD VALIDATION
# ---------------------------------------------------------------------------
REQUIRED_SCHEMAS: Dict[str, List[str]] = {
    "crm_quotes": [
        "quote_id",
        "account_id",
        "rep_id",
        "product_tier",
        "seat_count",
        "list_unit_price",
        "approved_discount_pct",
        "policy_max_discount_pct",
        "quoted_annual_value",
        "quote_date",
    ],
    "signed_contracts": [
        "contract_id",
        "quote_id",
        "account_id",
        "contract_start_date",
        "contract_end_date",
        "billing_frequency",
        "contracted_seats",
        "contracted_unit_price",
        "annual_escalator_pct",
        "escalator_effective_date",
        "included_api_quota",
        "overage_rate_per_1k_calls",
        "post_deal_credit_cap",
    ],
    "billing_invoices": [
        "invoice_id",
        "contract_id",
        "account_id",
        "billing_period_start",
        "billing_period_end",
        "billed_seats",
        "billed_unit_price",
        "escalator_applied_flag",
        "proration_factor_billed",
        "expected_proration_factor",
        "service_credits_deducted",
        "overage_amount_billed",
        "total_invoiced_amount",
        "payment_status",
    ],
    "product_usage_logs": [
        "usage_id",
        "account_id",
        "usage_month",
        "active_seats_provisioned",
        "api_calls_consumed",
        "included_api_quota",
        "billable_overage_calls",
    ],
}
