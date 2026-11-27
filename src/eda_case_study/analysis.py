"""Customer-level descriptive analyses used in the case-study notebook."""

import numpy as np
import pandas as pd


def monthly_acquisition(lines: pd.DataFrame) -> pd.Series:
    """Count customers by their first observed purchase month (1–12)."""
    first_month = lines.groupby("CustomerID")["FirstMonth"].first()
    return first_month.value_counts().reindex(range(1, 13), fill_value=0).sort_index().rename("New_Customers")


def next_month_retention(lines: pd.DataFrame) -> pd.Series:
    """Share of each month's active customers who are active next month.

    December is omitted because this dataset has no January 2020 observation.
    """
    active = lines.groupby("Month")["CustomerID"].agg(set)
    result = {
        month: len(active.get(month, set()) & active.get(month + 1, set())) / len(active[month])
        for month in range(1, 12) if month in active and active[month]
    }
    return pd.Series(result, dtype=float).reindex(range(1, 12)).rename("Retention")


def cohort_retention(lines: pd.DataFrame) -> pd.DataFrame:
    """Build a cohort-by-age matrix with customer activity percentages."""
    active_months = lines.groupby("CustomerID")["Month"].agg(set)
    first_month = lines.groupby("CustomerID")["FirstMonth"].first()
    matrix = pd.DataFrame(index=range(1, 13), columns=range(0, 12), dtype=float)
    for cohort_month in range(1, 13):
        members = first_month[first_month == cohort_month].index
        for age in range(0, 13 - cohort_month):
            matrix.loc[cohort_month, age] = 100 * np.mean(
                [(cohort_month + age) in active_months[customer] for customer in members]
            ) if len(members) else np.nan
    matrix.index.name = "Cohort_Month"
    matrix.columns.name = "Months_After_First_Purchase"
    return matrix


def build_rfm(transactions: pd.DataFrame, snapshot: str | pd.Timestamp = "2020-01-01") -> pd.DataFrame:
    """Calculate Recency, Frequency, Monetary value and four-bin RFM segments."""
    reference = pd.Timestamp(snapshot)
    rfm = transactions.groupby("CustomerID").agg(
        Recency=("Date", lambda dates: (reference - pd.to_datetime(dates).max()).days),
        Frequency=("TxnKey", "nunique"), Monetary=("Revenue", "sum"),
    )
    if len(rfm) < 4:
        raise ValueError("At least four customers are required to create quartile RFM scores")
    rfm["R"] = pd.qcut(rfm["Recency"], 4, labels=[4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["Frequency"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["M"] = pd.qcut(rfm["Monetary"], 4, labels=[1, 2, 3, 4]).astype(int)
    rfm["Score"] = rfm[["R", "F", "M"]].sum(axis=1)
    rfm["Segment"] = pd.cut(
        rfm["Score"], [0, 5, 7, 9, 12], labels=["Standard", "Silver", "Gold", "Premium"]
    )
    return rfm
