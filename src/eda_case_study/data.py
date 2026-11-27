"""Source-file loading, data inventory and construction of analysis tables."""

from pathlib import Path

import numpy as np
import pandas as pd

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SOURCE_FILES = {
    "sales": "Online_Sales.csv",
    "customers": "CustomersData.xlsx",
    "coupons": "Discount_Coupon.csv",
    "tax": "Tax_amount.xlsx",
    "spend": "Marketing_Spend.csv",
}


def load_sources(data_dir: str | Path) -> dict[str, pd.DataFrame]:
    """Load the five case-study inputs from ``data_dir``.

    Excel support requires ``openpyxl``. Dates are parsed at the boundary so
    downstream analysis receives consistent datetime columns.
    """
    root = Path(data_dir)
    missing = [filename for filename in SOURCE_FILES.values() if not (root / filename).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing source file(s) in {root}: {', '.join(missing)}")

    tables = {
        "sales": pd.read_csv(root / SOURCE_FILES["sales"], parse_dates=["Transaction_Date"]),
        "customers": pd.read_excel(root / SOURCE_FILES["customers"]),
        "coupons": pd.read_csv(root / SOURCE_FILES["coupons"]),
        "tax": pd.read_excel(root / SOURCE_FILES["tax"]),
        "spend": pd.read_csv(root / SOURCE_FILES["spend"]),
    }
    tables["spend"]["Date"] = pd.to_datetime(tables["spend"]["Date"], format="%m/%d/%Y")
    return tables


def summarize_tables(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return rows, columns, missing-cell and duplicate-row counts per table."""
    return pd.DataFrame(
        {
            name: {
                "rows": len(table),
                "columns": table.shape[1],
                "missing cells": int(table.isna().sum().sum()),
                "duplicate rows": int(table.duplicated().sum()),
            }
            for name, table in tables.items()
        }
    ).T


def prepare_analysis_tables(
    sales: pd.DataFrame,
    customers: pd.DataFrame,
    coupons: pd.DataFrame,
    tax: pd.DataFrame,
    spend: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Join source tables and derive line, transaction, and monthly-spend data.

    Returns ``(lines, transactions, monthly_spend, normalized_coupons)``.
    Each enrichment join is validated as many-to-one to prevent silent row
    multiplication. Transaction IDs are only unique within a customer.
    """
    lines = sales.drop(columns=["MonthName"], errors="ignore").copy()
    lines["Transaction_Date"] = pd.to_datetime(lines["Transaction_Date"])
    lines["Month"] = lines["Transaction_Date"].dt.month
    lines["MonthName"] = lines["Month"].map(dict(enumerate(MONTH_NAMES, start=1)))
    lines["TxnKey"] = lines["CustomerID"].astype(str) + "_" + lines["Transaction_ID"].astype(str)
    original_rows = len(lines)

    normalized_coupons = coupons.copy()
    normalized_coupons["Product_Category"] = normalized_coupons["Product_Category"].replace(
        {"Notebooks": "Notebooks & Journals"}
    )
    coupon_rates = normalized_coupons.drop_duplicates(
        ["Month", "Product_Category"]
    ).rename(columns={"Month": "MonthName"})
    lines = lines.merge(
        coupon_rates[["MonthName", "Product_Category", "Discount_pct"]],
        on=["MonthName", "Product_Category"], how="left", validate="m:1",
    )
    lines["Discount"] = np.where(
        lines["Coupon_Status"].eq("Used"), lines["Discount_pct"].fillna(0), 0
    ) / 100
    lines = lines.merge(tax, on="Product_Category", how="left", validate="m:1")
    lines = lines.merge(customers, on="CustomerID", how="left", validate="m:1")
    if len(lines) != original_rows:
        raise ValueError("A data enrichment join changed the number of sales lines")
    if lines["GST"].isna().any() or lines["Location"].isna().any():
        raise ValueError("Some sales lines have no matching tax rate or customer")

    lines["Gross"] = lines["Quantity"] * lines["Avg_Price"]
    lines["Net"] = lines["Gross"] * (1 - lines["Discount"])
    lines["TaxAmt"] = lines["Net"] * lines["GST"]
    lines["Revenue"] = lines["Net"] * (1 + lines["GST"]) + lines["Delivery_Charges"]
    lines["CouponUsed"] = lines["Coupon_Status"].eq("Used")
    first_date = lines.groupby("CustomerID")["Transaction_Date"].min().rename("FirstDate")
    lines = lines.merge(first_date, on="CustomerID", validate="m:1")
    lines["FirstMonth"] = lines["FirstDate"].dt.month
    lines["CustomerType"] = np.where(lines["Month"].eq(lines["FirstMonth"]), "New", "Existing")

    transactions = (
        lines.groupby("TxnKey")
        .agg(
            CustomerID=("CustomerID", "first"), Date=("Transaction_Date", "first"),
            Month=("Month", "first"), Revenue=("Revenue", "sum"), Units=("Quantity", "sum"),
            Delivery=("Delivery_Charges", "sum"), Net=("Net", "sum"), Tax=("TaxAmt", "sum"),
            CouponUsed=("CouponUsed", "any"),
        )
        .reset_index()
    )
    spend_by_day = spend.copy()
    spend_by_day["Date"] = pd.to_datetime(spend_by_day["Date"])
    spend_by_day["Month"] = spend_by_day["Date"].dt.month
    spend_by_day["Total_Spend"] = spend_by_day["Offline_Spend"] + spend_by_day["Online_Spend"]
    monthly_spend = spend_by_day.groupby("Month")[["Offline_Spend", "Online_Spend", "Total_Spend"]].sum()
    return lines, transactions, monthly_spend, normalized_coupons
