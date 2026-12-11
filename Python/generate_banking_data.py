from pathlib import Path
import time
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PATH = BASE_DIR / "Excel" / "Banking_Risk_Analysis_Raw.xlsx"

FIRST_NAMES = [
    "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Karthik", "Neha",
    "Arjun", "Divya", "Siddharth", "Pooja", "Rahul", "Kavya", "Aditya", "Meera",
    "Nikhil", "Riya", "Varun", "Shruti", "Pranav", "Tanvi", "Harsh", "Anjali",
    "Raghav", "Nandini", "Manish", "Pallavi"
]
LAST_NAMES = [
    "Sharma", "Patel", "Reddy", "Nair", "Verma", "Iyer", "Rao", "Kulkarni",
    "Mehta", "Joshi", "Desai", "Menon", "Gupta", "Bhat", "Chatterjee", "Kapoor",
    "Mishra", "Pillai", "Kaur", "Bansal", "Hegde", "Saxena", "Chauhan", "Shetty"
]
CITIES = ["Hyderabad", "Bengaluru", "Mumbai", "Chennai", "Pune", "Delhi NCR"]
REGIONS = {
    "Hyderabad": "South",
    "Bengaluru": "South",
    "Chennai": "South",
    "Mumbai": "West",
    "Pune": "West",
    "Delhi NCR": "North",
}
EMPLOYMENT_TYPES = ["Salaried", "Self-Employed", "Business Owner", "Contract"]
LOAN_TYPES = ["Personal", "Home", "Vehicle"]
LOAN_STATUSES = ["Approved", "Rejected", "Pending"]


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    monthly_rate = annual_rate / 12.0 / 100.0
    if monthly_rate == 0:
        return round(principal / tenure_months, 2)
    factor = (1 + monthly_rate) ** tenure_months
    emi = principal * monthly_rate * factor / (factor - 1)
    return round(float(emi), 2)


def generate_branches(num_branches: int = 20) -> pd.DataFrame:
    rows = []
    for i in range(1, num_branches + 1):
        city = CITIES[(i - 1) % len(CITIES)]
        rows.append({
            "Branch_ID": f"BR{i:03d}",
            "Branch_Name": f"{city} Meridian Branch {i}",
            "City": city,
            "Region": REGIONS[city],
        })
    return pd.DataFrame(rows)


def generate_customers(branches_df: pd.DataFrame, num_customers: int = 500) -> pd.DataFrame:
    branch_ids = branches_df["Branch_ID"].tolist()
    branch_city_map = dict(zip(branches_df["Branch_ID"], branches_df["City"]))

    all_pairs = [f"{f} {l}" for f in FIRST_NAMES for l in LAST_NAMES]
    RNG.shuffle(all_pairs)
    chosen_names = all_pairs[:num_customers]

    income_ranges = {
        "Salaried": (35000, 180000),
        "Self-Employed": (40000, 220000),
        "Business Owner": (60000, 350000),
        "Contract": (25000, 120000),
    }

    rows = []
    for i in range(1, num_customers + 1):
        branch_id = str(RNG.choice(branch_ids))
        emp_type = str(RNG.choice(EMPLOYMENT_TYPES, p=[0.55, 0.22, 0.15, 0.08]))
        age = int(RNG.integers(22, 63))
        low, high = income_ranges[emp_type]
        monthly_income = int(RNG.integers(low, high + 1))

        rows.append({
            "Customer_ID": f"CUS{i:04d}",
            "Customer_Name": chosen_names[(i - 1) % len(chosen_names)],
            "Age": age,
            "Employment_Type": emp_type,
            "Monthly_Income": monthly_income,
            "City": branch_city_map[branch_id],
            "Branch_ID": branch_id,
        })

    df = pd.DataFrame(rows)

    # Intentional data-quality issues in Customer_Details:
    # 1) Duplicate customer rows
    dup_rows = df.iloc[[4, 19, 47, 112, 205]].copy()
    df = pd.concat([df, dup_rows], ignore_index=True)

    # 2) Missing values in Monthly_Income and City
    df.loc[[12, 88, 164, 290], "Monthly_Income"] = np.nan
    df.loc[[25, 130, 240], "City"] = None

    # 3) Inconsistent city casing / whitespace / labels and employment labels
    df.loc[8, "City"] = "  hyderabad "
    df.loc[33, "City"] = "BENGALURU"
    df.loc[71, "City"] = "New Delhi"
    df.loc[15, "Employment_Type"] = "salaried "
    df.loc[94, "Employment_Type"] = "Self Employed"
    df.loc[177, "Employment_Type"] = "Biz Owner"

    # 4) Invalid age values and unusual monthly income
    df.loc[19, "Age"] = -5
    df.loc[103, "Age"] = 145
    df.loc[218, "Monthly_Income"] = 2500000

    return df


def generate_loans(customers_df: pd.DataFrame, num_loans: int = 700) -> pd.DataFrame:
    base_customers = customers_df.drop_duplicates(subset=["Customer_ID"], keep="first").reset_index(drop=True)
    cust_branch_map = dict(zip(base_customers["Customer_ID"], base_customers["Branch_ID"]))
    customer_ids = base_customers["Customer_ID"].tolist()

    start_dates = pd.date_range("2024-01-01", "2026-06-30", freq="D").strftime("%Y-%m-%d").tolist()
    rows = []

    for i in range(1, num_loans + 1):
        if i <= 420:
            cust_id = customer_ids[(i - 1) % len(customer_ids)]
        else:
            cust_id = str(RNG.choice(customer_ids[:250]))

        loan_type = str(RNG.choice(LOAN_TYPES, p=[0.40, 0.35, 0.25]))
        if loan_type == "Personal":
            amount = int(RNG.integers(50000, 1000001))
            rate = round(float(RNG.uniform(10.5, 18.0)), 2)
            tenure = int(RNG.choice([12, 24, 36, 48, 60]))
        elif loan_type == "Home":
            amount = int(RNG.integers(1500000, 9500001))
            rate = round(float(RNG.uniform(8.2, 11.5)), 2)
            tenure = int(RNG.choice([120, 180, 240, 300]))
        else:
            amount = int(RNG.integers(250000, 2500001))
            rate = round(float(RNG.uniform(8.8, 14.0)), 2)
            tenure = int(RNG.choice([36, 48, 60, 84]))

        emi = calculate_emi(amount, rate, tenure)
        app_date = str(RNG.choice(start_dates))
        status = str(RNG.choice(LOAN_STATUSES, p=[0.72, 0.16, 0.12]))

        rows.append({
            "Loan_ID": f"LN{i:05d}",
            "Customer_ID": cust_id,
            "Loan_Type": loan_type,
            "Loan_Amount": amount,
            "Interest_Rate": rate,
            "Loan_Tenure_Months": tenure,
            "EMI_Amount": emi,
            "Application_Date": app_date,
            "Loan_Status": status,
            "Branch_ID": cust_branch_map[cust_id],
        })

    df = pd.DataFrame(rows)

    # Intentional data-quality issues in Loan_Applications:
    # 1) Mixed date formats
    df.loc[3, "Application_Date"] = "15/03/2024"
    df.loc[27, "Application_Date"] = "2024-07-04"
    df.loc[64, "Application_Date"] = "08-11-2025"

    # 2) Inconsistent Loan_Status labels & missing Loan_Amount
    df.loc[11, "Loan_Status"] = "approved"
    df.loc[52, "Loan_Status"] = "Declined"
    df.loc[99, "Loan_Amount"] = np.nan

    return df


def generate_repayments(loans_df: pd.DataFrame, num_repayments: int = 3000) -> pd.DataFrame:
    eligible_loans = loans_df[loans_df["Loan_Status"].str.lower() == "approved"].reset_index(drop=True)
    if eligible_loans.empty:
        eligible_loans = loans_df.copy()

    due_date_pool = pd.date_range("2024-02-01", "2026-11-30", freq="D").to_pydatetime().tolist()
    loan_ids = eligible_loans["Loan_ID"].tolist()
    emi_amounts = eligible_loans["EMI_Amount"].astype(float).tolist()
    n_eligible = len(eligible_loans)

    rows = []
    for i in range(1, num_repayments + 1):
        idx = (i - 1) % n_eligible
        due_dt = due_date_pool[int(RNG.integers(0, len(due_date_pool)))]
        due_str = due_dt.strftime("%Y-%m-%d")
        amount_due = emi_amounts[idx]

        outcome = str(RNG.choice(
            ["Paid", "Late", "Partial", "Pending", "Overdue"],
            p=[0.62, 0.12, 0.10, 0.09, 0.07]
        ))

        if outcome == "Paid":
            days_offset = int(RNG.integers(-5, 1))
            payment_date = (due_dt + pd.Timedelta(days=days_offset)).strftime("%Y-%m-%d")
            amount_paid = amount_due
            status = "Paid"
        elif outcome == "Late":
            days_late = int(RNG.integers(1, 75))
            payment_date = (due_dt + pd.Timedelta(days=days_late)).strftime("%Y-%m-%d")
            amount_paid = amount_due
            status = "Paid"
        elif outcome == "Partial":
            days_offset = int(RNG.integers(-2, 20))
            payment_date = (due_dt + pd.Timedelta(days=days_offset)).strftime("%Y-%m-%d")
            amount_paid = round(amount_due * float(RNG.uniform(0.35, 0.85)), 2)
            status = "Partially Paid"
        elif outcome == "Pending":
            payment_date = None
            amount_paid = 0.0
            status = "Pending"
        else:
            payment_date = None
            amount_paid = 0.0
            status = "Overdue"

        rows.append({
            "Repayment_ID": f"REP{i:06d}",
            "Loan_ID": loan_ids[idx],
            "Due_Date": due_str,
            "Payment_Date": payment_date,
            "Amount_Due": amount_due,
            "Amount_Paid": amount_paid,
            "Payment_Status": status,
        })

    df = pd.DataFrame(rows)

    # Intentional data-quality issues in Repayment_History:
    # 1) Mixed date formats
    df.loc[6, "Due_Date"] = "02/05/2025"
    df.loc[18, "Payment_Date"] = "2025/09/14"

    # 2) Inconsistent Payment_Status labels
    df.loc[14, "Payment_Status"] = "PAID"
    df.loc[41, "Payment_Status"] = "Part Paid"
    df.loc[85, "Payment_Status"] = "overdue "

    # 3) Unusual numeric value (Amount_Paid exceeding Amount_Due)
    df.loc[120, "Amount_Paid"] = round(float(df.loc[120, "Amount_Due"]) * 1.5, 2)

    return df


def main() -> None:
    t0 = time.perf_counter()
    print("Generating datasets...")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    branches_df = generate_branches(20)
    customers_df = generate_customers(branches_df, 500)
    loans_df = generate_loans(customers_df, 700)
    repayments_df = generate_repayments(loans_df, 3000)

    print("Writing Excel workbook...")
    with pd.ExcelWriter(OUTPUT_PATH, engine="openpyxl") as writer:
        customers_df.to_excel(writer, sheet_name="Customer_Details", index=False)
        loans_df.to_excel(writer, sheet_name="Loan_Applications", index=False)
        repayments_df.to_excel(writer, sheet_name="Repayment_History", index=False)
        branches_df.to_excel(writer, sheet_name="Branch_Details", index=False)

    elapsed = time.perf_counter() - t0
    print(f"Done in {elapsed:.2f}s -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()