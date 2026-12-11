"""
Banking & Financial Risk Analytics Platform
Part 2: Application Configuration
"""

from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Existing Excel directory
EXCEL_DIR = BASE_DIR / "Excel"

# Default cleaned workbook
DEFAULT_WORKBOOK = (
    EXCEL_DIR / "Banking_Risk_Analysis_Cleaned.xlsx"
)

# Required Excel sheets
REQUIRED_SHEETS = [
    "Customer_Details",
    "Loan_Applications",
    "Repayment_History",
    "Branch_Details",
]

# Required columns for each sheet
REQUIRED_COLUMNS = {
    "Customer_Details": [
        "Customer_ID",
        "Customer_Name",
        "Age",
        "Employment_Type",
        "Monthly_Income",
        "City",
        "Branch_ID",
    ],

    "Loan_Applications": [
        "Loan_ID",
        "Customer_ID",
        "Loan_Type",
        "Loan_Amount",
        "Interest_Rate",
        "Loan_Tenure_Months",
        "EMI_Amount",
        "Application_Date",
        "Loan_Status",
        "Branch_ID",
    ],

    "Repayment_History": [
        "Repayment_ID",
        "Loan_ID",
        "Due_Date",
        "Payment_Date",
        "Amount_Due",
        "Amount_Paid",
        "Payment_Status",
    ],

    "Branch_Details": [
        "Branch_ID",
        "Branch_Name",
        "City",
        "Region",
    ],
}

# Allowed loan categories
LOAN_TYPES = [
    "Personal",
    "Home",
    "Vehicle",
]

# Allowed loan statuses
LOAN_STATUSES = [
    "Approved",
    "Rejected",
    "Pending",
]

# Allowed payment statuses
PAYMENT_STATUSES = [
    "Paid",
    "Pending",
    "Overdue",
    "Partially Paid",
]

# Reporting date
ANALYSIS_DATE = "2026-12-01"    