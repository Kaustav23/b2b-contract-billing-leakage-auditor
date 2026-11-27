# B2B Contract-to-Billing Revenue Leakage & Discount Waterfall Auditor

A modular, zero-hallucination Python & Streamlit forensic analytics application that reconciles B2B SaaS signed contracts against actual billing invoices and product usage telemetry to pinpoint uncollected earned revenue and quantify direct EBITDA profit recovery.

## Why This Exists (Plain-English Overview)

- **What this tool does:** Compares what every enterprise customer *agreed to pay* on their signed contract (plus actual metered usage) against what the company's billing system *actually invoiced*.
- **Why it matters:** Recovering uncollected earned revenue requires **$0 in marketing or sales acquisition cost**, meaning nearly every recovered dollar flows directly into company profit (**EBITDA**).
- **What leadership can do Monday morning:** Open prioritized account action backlogs, inspect side-by-side *Contract vs. Invoice Audit Receipts*, export formal **Audit & Retroactive Billing Notices**, audit sales rep discount overrides against policy floors, and simulate 12-month EBITDA recovery.

## Data Integrity & Anti-Hallucination Standards

- **Explicitly Labeled Simulation:** The built-in dataset is transparently labeled as a **Research-Calibrated Parametric Simulation (Deterministic Seed = 42)** covering 250 anonymized enterprise accounts (`ACC-1001`–`ACC-1250`) and 15 sales reps (`REP-01`–`REP-15`) over 8 quarters (2024–2025). Zero fabricated corporate brand names or fake customer records are used.
- **Custom Upload Mode:** Switch to **Upload Custom CSVs / Excel** in the sidebar to validate and audit your own 4 relational RevOps tables with automated schema and foreign-key integrity checks.
- **Multi-Currency Support:** Toggle instantly between **USD ($)** and **INR (₹)** across all KPIs, charts, tables, and downloadable audit memos.
- **Over-Billing Risk Separation:** Under-billing (revenue leakage) and over-billing (compliance/refund risk) are tracked independently per account so over-billing on one customer never masks leakage on another.

## Modular Repository Architecture

| File | Role |
|---|---|
| `requirements.txt` | Pinned compatible dependencies (`streamlit`, `pandas`, `numpy`, `scipy`, `plotly`, `openpyxl`, `pytest`). |
| `research_benchmarks.py` | Single source of truth for verified industry citations, ASC 606 / IFRS 15 rules, plain-English glossary, and `[Operational Model Parameter]` constants. |
| `data_generator.py` | Deterministic `np.random.default_rng(42)` generator for 4 referentially intact RevOps tables plus a strict schema & foreign-key validator for custom uploads. |
| `waterfall_reconciliation_engine.py` | Pure Pandas/NumPy/SciPy forensic engine computing Price Waterfall conservation identities, 4-vector leakage decomposition, Welch's t-test & Mann-Whitney U diagnostics, and recovery probability scoring. |
| `verdict_engine.py` | Executive decision engine producing ranked Open Leakage Backlogs, Sales Rep Governance Scorecards, remediation playbooks, downloadable Audit Notice memos (`.md`/`.txt`), and 12-month EBITDA simulations. |
| `visualizations.py` | Five publication-grade Plotly charts (Price Waterfall, Vector Bar + Donut, Rep Discount Scatter, Discount Box Plot, and 12-Month EBITDA Recovery Curve). |
| `app.py` | Five-tab Streamlit executive dashboard with layman-friendly KPI cards, custom CSS, interactive filters, plain-English glossary, and raw 4-table CSV ZIP export. |
| `tests/test_reconciliation.py` | Eight-test `pytest` suite verifying mathematical conservation laws, zero negative leakage artifacts, deterministic reproducibility, schema validation, and statistical/verdict invariants. |

## The 4 Forensic Leakage Vectors & ASC 606 / IFRS 15 Mapping

| Vector | Plain-English Cause | Accounting Reference |
|---|---|---|
| **Vector 1: Unauthorized Discount Overrun** | Sales reps stack discretionary discounts past `policy_max_discount_pct` without Deal-Desk sign-off. | [FASB ASC 606 / IFRS 15](https://storage.fasb.org/Comparison%20of%20Topic%20606%20and%20IFRS%2015.pdf) — Transaction Price & Concessions |
| **Vector 2: Missed Annual Price Escalator** | Multi-year contracts pass their 12-month anniversary without billing applying the signed 5%–8% uplift. | [PwC ASC 606 Guide 2.9](https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_2_scope_and__US/29contract_modificat_US.html) — Enforceable Contractual Pricing Terms |
| **Vector 3: Proration & Expired Credit Bugs** | Mid-cycle seat upgrades are under-prorated in spreadsheets, or one-time onboarding credits remain active past their cap. | [PwC ASC 606 Guide 2.9](https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_2_scope_and__US/29contract_modificat_US.html) — Contract Modifications & Consideration Payable |
| **Vector 4: Unbilled Metered Usage Overages** | Telemetry shows API calls above quota or provisioned seats above contracted seats with `$0` overage billed. | [PwC ASC 606 Guide 4.3](https://viewpoint.pwc.com/dt/us/en/pwc/accounting_guides/revenue_from_contrac/revenue_from_contrac_US/chapter_4_determinin_US/43variable_considera_US.html) — Variable Consideration |

## Auditable Mathematical Identities

Every account row and aggregate portfolio total enforces the following conservation laws:

```text
Gross List ARR - Policy-Approved Discounts = Target Contracted ARR
Target Contracted ARR - Unauthorized Discount Overrun = Net Signed Contract ARR
True Collectible ARR = Net Signed Contract ARR + Contracted Escalator Uplift
                       + True Prorated Upgrades + True Usage Overages - Valid Credits
Billing Leakage = max(0, True Collectible ARR - Actual Invoiced ARR)
Over-Billing Risk = max(0, Actual Invoiced ARR - True Collectible ARR)
Expected EBITDA Lift = sum(Account Leakage_i * Recovery Prob_i) * SaaS Gross Margin
```

Statistical diagnostics use **SciPy** (`ttest_ind(..., equal_var=False)` and `mannwhitneyu`) to test whether rep-overridden quotes drive statistically significant ARR leakage compared to Deal-Desk-compliant quotes—and whether higher discounting produces larger deal sizes.

## 4-Table Relational Data Schema

| Table | Primary / Foreign Keys | Key Audited Columns |
|---|---|---|
| `crm_quotes.csv` | `quote_id`, `account_id`, `rep_id` | `product_tier`, `seat_count`, `list_unit_price`, `approved_discount_pct`, `policy_max_discount_pct`, `quoted_annual_value`, `quote_date` |
| `signed_contracts.csv` | `contract_id`, `quote_id`, `account_id` | `billing_frequency`, `contracted_seats`, `contracted_unit_price`, `annual_escalator_pct`, `escalator_effective_date`, `included_api_quota`, `overage_rate_per_1k_calls`, `post_deal_credit_cap` |
| `billing_invoices.csv` | `invoice_id`, `contract_id`, `account_id` | `billing_period_start`, `billing_period_end`, `billed_seats`, `billed_unit_price`, `escalator_applied_flag`, `proration_factor_billed`, `expected_proration_factor`, `service_credits_deducted`, `overage_amount_billed`, `total_invoiced_amount`, `payment_status` |
| `product_usage_logs.csv` | `usage_id`, `account_id` | `usage_month`, `active_seats_provisioned`, `api_calls_consumed`, `included_api_quota`, `billable_overage_calls` |

## Verified Empirical Benchmarks

- **EY Revenue Assurance:** Typical organizations lose **1% to 5%** of realized EBITDA / earned revenue annually to billing and contract disconnects ([PureFacts citing EY](https://purefacts.com/blog/revenue-leakage-has-become-a-top-priority-for-cfos-in-2025); [Forbes](https://www.forbes.com/councils/forbestechcouncil/2021/08/16/slow-the-drip-of-revenue-leakage-in-recurring-revenue/)).
- **MGI Research:** **42%** of companies experience revenue leakage, and **59%** cite customer friction from billing disputes ([MGI Research — State of Monetization](https://mgiresearch.com/research/state-of-monetization/)).
- **World Commerce & Contracting (WCC, formerly IACCM):** Up to **9.2%** average contract value erosion across the commercial lifecycle, updated to **8.6%** in a joint Deloitte & WCC study ([Deloitte US](https://www.deloitte.com/us/en/services/tax/articles/contract-management-lifecycle-insights.html); [WorldCC](https://news.worldcc.com/news-from-worldcc/are-organizations-unlocking-their-full-financial-potential)).
- **Deloitte & PwC Commercial Pricing:** List-to-Pocket Price Waterfall decomposition and EBITDA margin flow-through ([Deloitte Dynamic Pricing](https://www.deloitte.com/ce/en/services/consulting/services/dynamic-pricing.html); [Conga Price Waterfall Analysis](https://conga.com/resources/blog/price-waterfall-analysis)).
- **FASB ASC 606 / IASB IFRS 15:** Authoritative revenue recognition rules for contract modifications and variable consideration ([FASB Topic 606 Comparison](https://storage.fasb.org/Comparison%20of%20Topic%20606%20and%20IFRS%2015.pdf); [IFRS 15](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-15-revenue-from-contracts-with-customers/)).

## Quick Start

```bash
# 1. Clone or unzip the repository
cd b2b_revenue_leakage_auditor

# 2. Create a virtual environment and install pinned dependencies
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Run the forensic unit test suite
pytest -v

# 4. Launch the interactive Streamlit dashboard
streamlit run app.py
```
