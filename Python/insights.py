"""Evidence-based management insights from validated banking summaries.

Works with the existing Python.analysis and Python.ai_report modules.
Insights are calculated in Python before any LLM explanation.
"""
from __future__ import annotations

from typing import Any
import pandas as pd


def _money(value: float) -> str:
    return f"INR {float(value):,.2f}"


def generate_management_insights(
    kpis: dict[str, Any],
    category_df: pd.DataFrame,
    branch_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
) -> list[dict[str, str]]:
    """Return five grounded observations, including explicit no-data cases."""
    insights: list[dict[str, str]] = []

    if not category_df.empty and 'Approved Loan Amount' in category_df:
        top = category_df.loc[category_df['Approved Loan Amount'].idxmax()]
        total = float(kpis.get('Approved Loan Amount', 0))
        share = float(top['Approved Loan Amount']) / total * 100 if total > 0 else 0
        insights.append({
            'title': 'Approved loan concentration',
            'finding': f"{top['Loan_Type']} has the largest approved loan value: {_money(top['Approved Loan Amount'])} ({share:.1f}% of approved value).",
            'recommendation': 'Review product concentration and compare approval rates and repayment outcomes by loan type.',
        })
    else:
        insights.append({'title': 'Approved loan concentration', 'finding': 'No category summary is available.',
                         'recommendation': 'Validate loan categories and approved loan amounts.'})

    if not branch_df.empty and 'Recorded Overdue Amount' in branch_df:
        top = branch_df.loc[branch_df['Recorded Overdue Amount'].idxmax()]
        insights.append({
            'title': 'Branch overdue concentration',
            'finding': f"{top['Branch_Name']} has the highest recorded overdue EMI amount: {_money(top['Recorded Overdue Amount'])}.",
            'recommendation': 'Compare overdue rates and sample coverage before prioritising branch-level follow-up.',
        })
    else:
        insights.append({'title': 'Branch overdue concentration', 'finding': 'No branch summary is available.',
                         'recommendation': 'Validate branch relationships and repayment records.'})

    count = int(kpis.get('Overdue Account Count', 0))
    represented = int(kpis.get('Loans Represented in Repayments', 0))
    percentage = float(kpis.get('Overdue Account Percentage', 0))
    insights.append({
        'title': 'Overdue loan incidence',
        'finding': f'{count:,} of {represented:,} loans represented in repayment records have an unpaid past-due instalment ({percentage:.1f}%).',
        'recommendation': 'Review the ageing of overdue instalments and investigate missing or inconsistent repayment dates.',
    })

    high = int(kpis.get('High-Risk Accounts', 0))
    insights.append({
        'title': 'High-risk operational flags',
        'finding': f'{high:,} distinct loans have at least one currently unpaid instalment over 30 days late.',
        'recommendation': 'Prioritise manual review; this simplified flag is not a prediction of default.',
    })

    if not monthly_df.empty and {'Month', 'Received_As_Of'}.issubset(monthly_df.columns):
        valid = monthly_df.dropna(subset=['Month', 'Received_As_Of'])
        if not valid.empty:
            peak = valid.loc[valid['Received_As_Of'].idxmax()]
            low = valid.loc[valid['Received_As_Of'].idxmin()]
            finding = (f"Recorded collections peaked in {pd.Timestamp(peak['Month']):%b %Y} at {_money(peak['Received_As_Of'])}; "
                       f"the lowest observed month was {pd.Timestamp(low['Month']):%b %Y} at {_money(low['Received_As_Of'])}.")
        else:
            finding = 'No valid dated repayment totals are available.'
    else:
        finding = 'No valid dated repayment totals are available.'
    insights.append({
        'title': 'Monthly repayment pattern',
        'finding': finding,
        'recommendation': 'Check monthly record coverage and payment-date quality before interpreting seasonal changes.',
    })
    return insights


def insights_as_evidence(insights: list[dict[str, str]]) -> dict:
    """Supply these verified statements as evidence to the existing ask_ai function."""
    return {'kpis': {'Management insight count': len(insights)}, 'verified_insights': insights,
            'definitions': {'source': 'Calculated aggregates from cleaned workbook',
                            'limitation': 'Sampled EMI balances are not outstanding loan principal.'}}
