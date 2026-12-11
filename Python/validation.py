"""
Excel workbook validation module.

Validates:
1. Required worksheets
2. Required columns
3. Missing primary keys
4. Duplicate primary keys
5. Foreign-key relationships
"""

from pathlib import Path
from io import BytesIO

import pandas as pd

from Python.config import (
    REQUIRED_SHEETS,
    REQUIRED_COLUMNS,
)


def load_excel_workbook(file_source):
    """
    Load the four required Excel worksheets.
    """

    excel_file = pd.ExcelFile(
        file_source,
        engine="openpyxl"
    )

    missing_sheets = [
        sheet
        for sheet in REQUIRED_SHEETS
        if sheet not in excel_file.sheet_names
    ]

    if missing_sheets:
        raise ValueError(
            f"Missing required sheets: {missing_sheets}"
        )

    datasets = {}

    for sheet_name in REQUIRED_SHEETS:
        datasets[sheet_name] = pd.read_excel(
            excel_file,
            sheet_name=sheet_name
        )

    return datasets

def validate_required_columns(datasets):
    """
    Check whether each dataset contains
    the required columns.
    """

    errors = []

    for sheet_name, required_columns in (
        REQUIRED_COLUMNS.items()
    ):

        dataframe = datasets[sheet_name]

        missing_columns = [
            column
            for column in required_columns
            if column not in dataframe.columns
        ]

        if missing_columns:
            errors.append(
                f"{sheet_name}: Missing columns "
                f"{missing_columns}"
            )

    return errors


def validate_primary_keys(datasets):
    """
    Check missing and duplicate primary keys.
    """

    errors = []

    primary_keys = {
        "Customer_Details": "Customer_ID",
        "Loan_Applications": "Loan_ID",
        "Repayment_History": "Repayment_ID",
        "Branch_Details": "Branch_ID",
    }

    for sheet_name, primary_key in primary_keys.items():

        dataframe = datasets[sheet_name]

        if primary_key not in dataframe.columns:
            continue

        missing_count = (
            dataframe[primary_key].isna().sum()
        )

        duplicate_count = (
            dataframe[primary_key].duplicated().sum()
        )

        if missing_count > 0:
            errors.append(
                f"{sheet_name}: {missing_count} "
                f"missing {primary_key} values"
            )

        if duplicate_count > 0:
            errors.append(
                f"{sheet_name}: {duplicate_count} "
                f"duplicate {primary_key} values"
            )

    return errors


def validate_relationships(datasets):
    """
    Validate foreign-key relationships
    across the banking datasets.
    """

    errors = []

    customers = datasets["Customer_Details"]
    loans = datasets["Loan_Applications"]
    repayments = datasets["Repayment_History"]
    branches = datasets["Branch_Details"]

    # Customer -> Branch
    invalid_customer_branches = (
        ~customers["Branch_ID"].isin(
            branches["Branch_ID"]
        )
    ).sum()

    if invalid_customer_branches > 0:
        errors.append(
            f"{invalid_customer_branches} customers "
            "reference invalid branches"
        )

    # Loan -> Customer
    invalid_loan_customers = (
        ~loans["Customer_ID"].isin(
            customers["Customer_ID"]
        )
    ).sum()

    if invalid_loan_customers > 0:
        errors.append(
            f"{invalid_loan_customers} loans "
            "reference invalid customers"
        )

    # Loan -> Branch
    invalid_loan_branches = (
        ~loans["Branch_ID"].isin(
            branches["Branch_ID"]
        )
    ).sum()

    if invalid_loan_branches > 0:
        errors.append(
            f"{invalid_loan_branches} loans "
            "reference invalid branches"
        )

    # Repayment -> Loan
    invalid_repayment_loans = (
        ~repayments["Loan_ID"].isin(
            loans["Loan_ID"]
        )
    ).sum()

    if invalid_repayment_loans > 0:
        errors.append(
            f"{invalid_repayment_loans} repayments "
            "reference invalid loans"
        )

    return errors


def validate_workbook(datasets):
    """
    Run all workbook validation checks.

    Returns a dictionary containing
    validation status and errors.
    """

    errors = []

    # Validate columns first
    column_errors = validate_required_columns(
        datasets
    )

    errors.extend(column_errors)

    # Avoid relationship checks when required
    # columns are missing.
    if not column_errors:

        errors.extend(
            validate_primary_keys(datasets)
        )

        errors.extend(
            validate_relationships(datasets)
        )

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
    }


def get_dataset_summary(datasets):
    """
    Return record counts for each dataset.
    """

    summary = {}

    for sheet_name, dataframe in datasets.items():

        summary[sheet_name] = {
            "rows": len(dataframe),
            "columns": len(dataframe.columns),
        }

    return summary