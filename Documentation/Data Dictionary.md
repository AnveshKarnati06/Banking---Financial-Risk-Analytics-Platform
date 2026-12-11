# Data Dictionary

## Customer_Details

| Column          | Type         | Meaning / validation                                                               |
| --------------- | ------------ | ---------------------------------------------------------------------------------- |
| Customer_ID     | Text         | `CUS0001` style; unique after removing five intentional duplicate rows           |
| Customer_Name   | Text         | Synthetic first/last name                                                          |
| Age             | Integer      | Typical generated ages 22–62; deliberate invalid values −5 and 145               |
| Employment_Type | Text         | Salaried, Self-Employed, Business Owner, Contract; intentional label variants      |
| Monthly_Income  | Number (INR) | Positive monthly income; deliberate blanks and outlier 2,500,000                   |
| City            | Text         | Hyderabad, Bengaluru, Mumbai, Chennai, Pune, Delhi NCR; deliberate variants/blanks |
| Branch_ID       | Text         | `BR001` style; foreign key to Branch_Details                                     |

## Loan_Applications

| Column             | Type                | Meaning / validation                                                            |
| ------------------ | ------------------- | ------------------------------------------------------------------------------- |
| Loan_ID            | Text                | `LN00001` style; unique                                                       |
| Customer_ID        | Text                | Foreign key to Customer_Details                                                 |
| Loan_Type          | Text                | Personal, Home, Vehicle                                                         |
| Loan_Amount        | Number (INR)        | Requested principal; one intentional blank                                      |
| Interest_Rate      | Decimal             | Annual percentage rate, e.g. 10.5 means 10.5%                                   |
| Loan_Tenure_Months | Integer             | Loan term in months                                                             |
| EMI_Amount         | Decimal (INR)       | Formula-based monthly EMI, rounded to two decimals                              |
| Application_Date   | Date after cleaning | Generated dates 2024-01-01 to 2026-06-30; mixed text formats intentionally      |
| Loan_Status        | Text                | Approved, Rejected, Pending; intentional `approved` and `Declined` variants |
| Branch_ID          | Text                | Inherited from customer's branch                                                |

## Repayment_History

| Column         | Type                | Meaning / validation                                                         |
| -------------- | ------------------- | ---------------------------------------------------------------------------- |
| Repayment_ID   | Text                | `REP000001` style; unique                                                  |
| Loan_ID        | Text                | Foreign key to Loan_Applications, normally approved loans                    |
| Due_Date       | Date after cleaning | Randomly sampled dates; **not a validated monthly EMI schedule**       |
| Payment_Date   | Date or blank       | May be blank for unpaid records; inspect mixed formats and cutoff violations |
| Amount_Due     | Decimal (INR)       | EMI amount for selected loan                                                 |
| Amount_Paid    | Decimal (INR)       | Recorded payment; one deliberate overpayment                                 |
| Payment_Status | Text                | Paid, Partially Paid, Pending, Overdue; intentional variants                 |

## Branch_Details

| Column      | Type | Meaning / validation    |
| ----------- | ---- | ----------------------- |
| Branch_ID   | Text | `BR001` style; unique |
| Branch_Name | Text | Fictional branch name   |
| City        | Text | Branch city             |
| Region      | Text | South, West, North      |

## Relationships

- Branch_Details[Branch_ID] 1 → many Customer_Details[Branch_ID]
- Customer_Details[Customer_ID] 1 → many Loan_Applications[Customer_ID]
- Loan_Applications[Loan_ID] 1 → many Repayment_History[Loan_ID]

In Power BI, use a single active path Branch → Customer → Loan → Repayment to avoid ambiguous branch filtering. Remove customer duplicates before establishing relationships.

## Derived fields and business definitions

| Field / KPI            | Rule                                                                                   |
| ---------------------- | -------------------------------------------------------------------------------------- |
| EMI                    | `P*r*(1+r)^n / ((1+r)^n-1)`, `r = annual_rate/1200`; zero-rate EMI = P/n           |
| Recorded_Unpaid_Amount | `MAX(0, Amount_Due - Amount_Paid)` for each repayment record                         |
| Overdue_Days           | `MAX(0, (Payment_Date if paid else Analysis_Date) - Due_Date)`; validate dates first |
| Current_Overdue_Amount | Unpaid amount where Due_Date < Analysis_Date                                           |
| Overdue_Account_Count  | Distinct Loan_ID with at least one unpaid instalment past due                          |
| Overdue_Account_Pct    | Overdue_Account_Count / distinct loans represented in repayment history                |
| Training_Risk_Category | 0 Low; 1–30 Medium; 31–60 High; >60 Critical                                         |
