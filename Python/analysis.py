"""Financial analysis for the cleaned banking workbook.

All outstanding balances here represent *recorded unpaid instalments*, not
contractual outstanding principal. Analysis is performed as of a fixed date.
"""
from __future__ import annotations

from typing import Any
import pandas as pd
import numpy as np

try:
    from Python.config import ANALYSIS_DATE as CONFIG_ANALYSIS_DATE
except Exception:
    CONFIG_ANALYSIS_DATE = "2026-12-01"

ANALYSIS_DATE = pd.Timestamp(CONFIG_ANALYSIS_DATE)


def _money(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def prepare_data(
    datasets: dict[str, pd.DataFrame],
    as_of: str | pd.Timestamp = ANALYSIS_DATE,
) -> dict[str, Any]:
    """Create analysis copies without changing uploaded source DataFrames."""
    cutoff = pd.Timestamp(as_of).normalize()
    c = datasets["Customer_Details"].copy()
    l = datasets["Loan_Applications"].copy()
    r = datasets["Repayment_History"].copy()
    b = datasets["Branch_Details"].copy()

    for frame in (c, l, r, b):
        frame.columns = frame.columns.astype(str).str.strip()

    for frame, fields in (
        (c, ["Customer_ID", "Branch_ID"]),
        (l, ["Loan_ID", "Customer_ID", "Branch_ID"]),
        (r, ["Repayment_ID", "Loan_ID"]),
        (b, ["Branch_ID"]),
    ):
        for field in fields:
            frame[field] = frame[field].astype("string").str.strip()

    for field in ("Loan_Amount", "EMI_Amount"):
        l[field] = _money(l[field])
    for field in ("Amount_Due", "Amount_Paid"):
        r[field] = _money(r[field])

    l["Loan_Status"] = l["Loan_Status"].astype("string").str.strip().str.title()
    l["Loan_Type"] = l["Loan_Type"].astype("string").str.strip().str.title()
    r["Payment_Status"] = r["Payment_Status"].astype("string").str.strip().str.title()

    for field in ("Due_Date", "Payment_Date"):
        r[field] = pd.to_datetime(r[field], errors="coerce", dayfirst=False)
    l["Application_Date"] = pd.to_datetime(l["Application_Date"], errors="coerce", dayfirst=False)

    # Treat missing amounts as unknown, not zero, to avoid inventing payments.
    valid_amounts = r["Amount_Due"].ge(0) & r["Amount_Paid"].ge(0)
    r["Recorded_Unpaid"] = (r["Amount_Due"] - r["Amount_Paid"]).clip(lower=0).where(valid_amounts)
    r["Currently_Overdue"] = r["Due_Date"].lt(cutoff) & r["Recorded_Unpaid"].gt(0)
    r["Recorded_Overdue"] = r["Recorded_Unpaid"].where(r["Currently_Overdue"], 0)
    r["Current_Overdue_Days"] = (
        (cutoff - r["Due_Date"]).dt.days.clip(lower=0).where(r["Currently_Overdue"], 0)
    )
    r["Current_Risk"] = np.select(
        [
            r["Current_Overdue_Days"].gt(60),
            r["Current_Overdue_Days"].gt(30),
            r["Current_Overdue_Days"].gt(0),
        ],
        ["Critical", "High", "Medium"],
        default="Low / Not overdue",
    )

    # Payments made after the analysis date should not count as received as-of that date.
    r["Received_As_Of"] = r["Amount_Paid"].where(r["Payment_Date"].le(cutoff), 0)
    r["Received_As_Of"] = r["Received_As_Of"].where(r["Amount_Paid"].notna())

    # Attach attributes via lookups, avoiding multiplication from join duplicates.
    customer_lookup = c.drop_duplicates("Customer_ID").set_index("Customer_ID")
    branch_lookup = b.drop_duplicates("Branch_ID").set_index("Branch_ID")
    l["Branch_Name"] = l["Branch_ID"].map(branch_lookup["Branch_Name"])
    l["Region"] = l["Branch_ID"].map(branch_lookup["Region"])
    l["City"] = l["Customer_ID"].map(customer_lookup["City"])
    l["Employment_Type"] = l["Customer_ID"].map(customer_lookup["Employment_Type"])

    loan_lookup = l.drop_duplicates("Loan_ID").set_index("Loan_ID")
    for field in ("Loan_Type", "Branch_ID", "Branch_Name", "Region", "City", "Employment_Type"):
        r[field] = r["Loan_ID"].map(loan_lookup[field])

    return {
        "customers": c,
        "loans": l,
        "repayments": r,
        "branches": b,
        "as_of": cutoff,
    }


def calculate_kpis(data: dict[str, Any]) -> dict[str, float | int]:
    c, l, r = data["customers"], data["loans"], data["repayments"]
    approved = l["Loan_Status"].eq("Approved")
    overdue_loans = r.loc[r["Currently_Overdue"], "Loan_ID"].nunique()
    represented_loans = r["Loan_ID"].nunique()
    high_risk = r.loc[
        r["Currently_Overdue"] & r["Current_Overdue_Days"].gt(30), "Loan_ID"
    ].nunique()
    due_as_of = r["Due_Date"].le(data["as_of"])
    due_amount = r.loc[due_as_of, "Amount_Due"].sum()
    collected_due = r.loc[due_as_of, "Received_As_Of"].sum()

    return {
        "Total Customers": int(c["Customer_ID"].nunique()),
        "Total Loans": int(l["Loan_ID"].nunique()),
        "Total Loan Amount": float(l["Loan_Amount"].sum()),
        "Approved Loan Amount": float(l.loc[approved, "Loan_Amount"].sum()),
        "Average Loan Amount": float(l["Loan_Amount"].mean()),
        "Total Repayments Received": float(r["Received_As_Of"].sum()),
        "Recorded Outstanding Amount": float(r["Recorded_Unpaid"].sum()),
        "Recorded Overdue Amount": float(r["Recorded_Overdue"].sum()),
        "Overdue Account Count": int(overdue_loans),
        "Overdue Account Percentage": (
            float(overdue_loans / represented_loans * 100) if represented_loans else 0.0
        ),
        "High-Risk Accounts": int(high_risk),
        "Due Collection Rate": float(collected_due / due_amount * 100) if due_amount else 0.0,
        "Loans Represented in Repayment History": int(represented_loans),
    }


def category_summary(data: dict[str, Any]) -> pd.DataFrame:
    loans, repayments = data["loans"], data["repayments"]
    approved = loans.loc[loans["Loan_Status"].eq("Approved")]
    volume = loans.groupby("Loan_Type", dropna=False)["Loan_ID"].nunique().rename("Applications")
    value = approved.groupby("Loan_Type", dropna=False)["Loan_Amount"].sum().rename("Approved Loan Amount")
    overdue = (
        repayments.groupby("Loan_Type", dropna=False)["Recorded_Overdue"]
        .sum()
        .rename("Recorded Overdue Amount")
    )
    return (
        pd.concat([volume, value, overdue], axis=1)
        .fillna(0)
        .reset_index()
        .rename(columns={"index": "Loan_Type"})
    )


def branch_summary(data: dict[str, Any]) -> pd.DataFrame:
    loans, repayments = data["loans"], data["repayments"]
    approved = loans.loc[loans["Loan_Status"].eq("Approved")]
    value = (
        approved.groupby("Branch_Name", dropna=False)["Loan_Amount"]
        .sum()
        .rename("Approved Loan Amount")
    )
    overdue = (
        repayments.groupby("Branch_Name", dropna=False)["Recorded_Overdue"]
        .sum()
        .rename("Recorded Overdue Amount")
    )
    return (
        pd.concat([value, overdue], axis=1)
        .fillna(0)
        .reset_index()
        .rename(columns={"index": "Branch_Name"})
        .sort_values("Recorded Overdue Amount", ascending=False)
    )


def monthly_repayments(data: dict[str, Any]) -> pd.DataFrame:
    r = data["repayments"]
    received = r.loc[r["Payment_Date"].notna() & r["Payment_Date"].le(data["as_of"])].copy()
    received["Month"] = received["Payment_Date"].dt.to_period("M").dt.to_timestamp()
    return (
        received.groupby("Month", as_index=False)["Received_As_Of"]
        .sum()
        .sort_values("Month")
    )


def data_warnings(data: dict[str, Any]) -> list[str]:
    """Warnings for known limitations, not a replacement for comprehensive validation."""
    l, r = data["loans"], data["repayments"]
    issues = []
    if l["Loan_Amount"].isna().any() or r[["Amount_Due", "Amount_Paid"]].isna().any().any():
        issues.append("Missing or non-numeric financial values were found. Review before relying on totals.")
    if r["Due_Date"].isna().any() or r.loc[r["Amount_Paid"].gt(0), "Payment_Date"].isna().any():
        issues.append("Some due dates are invalid, or positive payments have no valid payment date.")
    if r["Amount_Paid"].gt(r["Amount_Due"]).any():
        issues.append("Some payments exceed the scheduled amount due; investigate overpayments.")
    application = r["Loan_ID"].map(l.drop_duplicates("Loan_ID").set_index("Loan_ID")["Application_Date"])
    if r["Due_Date"].lt(application).any():
        issues.append("Some repayment due dates precede their loan application dates.")
    if r["Payment_Date"].gt(data["as_of"]).any():
        issues.append("Some payment dates are later than the analysis date and are excluded from receipts.")
    issues.append(
        "Outstanding and overdue values reflect sampled EMI records, not contractual outstanding principal."
    )
    return issues