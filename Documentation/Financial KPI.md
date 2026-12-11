# Financial KPI

## Status

**Template: populate with actual values after Excel cleaning and Power BI validation.** No performance findings are claimed yet.

## Reporting assumptions

- **Reporting date:** _Choose one fixed date and use it in Excel and Power BI._
- **Population:** 500 unique synthetic customers, 700 loan applications, 3,000 repayment records, 20 branches before exclusions.
- **Approved amount:** proxy for loan issuance; the dataset does not contain a disbursement event.
- **Outstanding amount:** only the recorded unpaid portion of sampled EMI records, **not** outstanding principal.
- **Risk categories:** rule-based overdue-day bands, not predictions of default.

## KPI catalogue

| KPI                         | Calculation                                                                            | Meaning / caveat                                 |
| --------------------------- | -------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Total Customers             | DISTINCTCOUNT(Customer_ID)                                                             | Unique customers                                 |
| Total Loans                 | DISTINCTCOUNT(Loan_ID)                                                                 | Applications, not necessarily disbursements      |
| Total Loan Amount           | SUM(Loan_Amount)                                                                       | Requested loan value, all statuses               |
| Approved Loan Amount        | SUM(Loan_Amount) filtered to Approved                                                  | Approved-value proxy for issuance                |
| Average Loan Amount         | Total Loan Amount / Total Loans                                                        | Average requested principal                      |
| Total Repayments Received   | SUM(Amount_Paid)                                                                       | Recorded receipts; inspect anomalous overpayment |
| Recorded Outstanding Amount | SUM(MAX(0, Amount_Due − Amount_Paid)) per row                                         | Sampled unpaid instalment balance                |
| Recorded Overdue Amount     | Same unpaid amount where Due_Date < analysis date                                      | Unpaid and past due only                         |
| Overdue Account Count       | DISTINCTCOUNT(Loan_ID) with recorded unpaid past-due instalment                        | Loans, not repayment rows                        |
| Overdue Account %           | Overdue Account Count / DISTINCTCOUNT(Loan_ID in repayment sample)                     | Explicit sample denominator                      |
| High-Risk Accounts          | DISTINCTCOUNT(Loan_ID) with at least one currently unpaid instalment 31+ days past due | Operational review flag                          |

## Report pages

1. **Executive Financial Overview:** KPI cards, loan status distribution, loan trends.
2. **Loan Portfolio Analysis:** loan category volume/value, branch approved vs recorded unpaid amounts, city and employment segments.
3. **Repayment and Risk Analysis:** monthly payments, overdue loans, recorded overdue amounts, branch/type risk flags and collection rate.
