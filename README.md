# E-commerce marketing and sales: an exploratory data analysis

This repository studies an online retailer's 2019 sales, customer behaviour,
discounts, taxes, product mix and marketing spend. The analysis is presented as
a question-led case study: **business question → EDA method → result → caveat →
decision to test**.

The full narrative, charts and findings are in
[`Business_Case_Study_1_Digvijaysingh_Gour.ipynb`](Business_Case_Study_1_Digvijaysingh_Gour.ipynb).
The notebook is preserved as the original, standalone case study. Reusable
Python functions that mirror its data preparation and customer analyses live in
[`src/eda_case_study`](src/eda_case_study/).

## EDA concepts and where to find them

| EDA concept | What it helps answer | Notebook section | Reusable code |
|---|---|---|---|
| Data inventory and profiling | What tables, columns, missing values and duplicate records do we have? | **Load the data and inspect each table** | `data.load_sources`, `data.summarize_tables` |
| Key coverage and join validation | Do customer, category and coupon keys match? Will joins multiply or drop sales rows? | **Data quality checks and joins** | `data.prepare_analysis_tables` uses pandas `validate="m:1"` and row-count checks |
| Derived measures | How should discounts, tax, delivery and revenue be calculated consistently? | **Data quality checks and joins** | `data.prepare_analysis_tables` derives `Gross`, `Net`, `TaxAmt`, `Revenue` and transaction keys |
| Descriptive summaries and seasonality | When does revenue peak, and how do sales vary by category, location, weekday and month? | **Business at a glance**, **Seasonality by category and location**, **Daily sales** | Notebook aggregations/plots; monthly spend is prepared in `data.prepare_analysis_tables` |
| Customer acquisition and repeat behaviour | When do customers first appear, return the next month, or return by cohort age? | **Acquisition**, **Retention**, **Cohort retention** | `analysis.monthly_acquisition`, `analysis.next_month_retention`, `analysis.cohort_retention` |
| Customer value segmentation | Which customers are recent, frequent and high-spending? | **Customer segmentation with RFM** | `analysis.build_rfm` |
| Distribution-aware comparisons | Do coupon transactions differ in value, and are findings robust to skew/outliers? | **Coupons and revenue**; **Do behaviours differ across groups?** | Notebook uses Welch t-test with Mann–Whitney U and ANOVA with Kruskal–Wallis |
| Concentration and Pareto analysis | How much revenue depends on top products and customers? | **Products**; **Customer segmentation with RFM** | Product ranking and cumulative revenue analysis in the notebook |
| Association versus causation | Do marketing spend and revenue move together at monthly/daily level? | **Marketing spend versus revenue** | Notebook uses Pearson/Spearman correlations and explicitly discusses seasonality/confounding |
| Limitations and test design | What cannot be concluded from one observational year? | **Limitations and next steps** | Read alongside coupon, delivery and marketing analyses before acting |

Notebook section names are shown above so the guide remains stable if cell
numbers change. The Python module names identify the related extracted,
reusable calculations; visual exploration and case-specific recommendations
remain in the notebook.

## Repository layout

```text
.
├── Business_Case_Study_1_Digvijaysingh_Gour.ipynb  # Original case study
├── README.md
├── requirements.txt
├── src/eda_case_study/
│   ├── __init__.py
│   ├── analysis.py       # Acquisition, retention, cohort and RFM helpers
│   └── data.py           # Input loading, profiling, joins and derived tables
└── tests/
    └── test_analysis.py  # Small deterministic examples for customer metrics
```

## Data and setup

The five case-study data files are not stored in this repository. Place them in
a local `data/` directory (or another directory you choose):

- `Online_Sales.csv`
- `CustomersData.xlsx`
- `Discount_Coupon.csv`
- `Tax_amount.xlsx`
- `Marketing_Spend.csv`

Install the analysis dependencies in a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

To install the package and its small test suite in editable mode, use
`python -m pip install -e '.[test]'`, then run `pytest` from the repository
root.

Load and prepare the source data from Python:

```python
from eda_case_study import load_sources, prepare_analysis_tables

tables = load_sources("data")
lines, transactions, monthly_spend, coupons = prepare_analysis_tables(**tables)
```

The package uses the `src/` layout. For a local editable install, run
`python -m pip install -e .` from the repository root. The notebook also
contains its original interactive loading and plotting flow and can be opened
in Jupyter or Google Colab; its first download cell fetches the case files.

## Analysis notes and interpretation

- The case defines invoice revenue as `Quantity × Avg_Price × (1 − Discount) ×
  (1 + GST) + Delivery_Charges`. A discount is applied only when
  `Coupon_Status == "Used"`.
- `Transaction_ID` is reused across customers, so the analysis identifies an
  order with `CustomerID + Transaction_ID`.
- Coupon categories are normalized from `Notebooks` to `Notebooks & Journals`.
  Missing coupon rules for used coupons receive a zero discount, as in the
  notebook.
- New customer counts are based on first observed purchase in 2019; January is
  inflated because the data starts in January even though customer tenure may
  predate it.
- Revenue is not profit because product costs are unavailable. Marketing,
  delivery and coupon findings are observational; correlations do not establish
  causal effects. The notebook recommends controlled tests where decisions
  require causal evidence.
- Currency is labelled as Indian rupees in the notebook, but the source files
  contain no currency field.

The tests exercise acquisition, next-month retention and cohort calculations
using tiny in-memory examples; they do not require the case-study files.
