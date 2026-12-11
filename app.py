"""Meridian Banking Risk Intelligence: data intake, overview and AI Q&A.
Run from project root: python -m streamlit run app.py
"""
from pathlib import Path
import hashlib
import streamlit as st
from Python.config import DEFAULT_WORKBOOK, REQUIRED_SHEETS
from Python.validation import load_excel_workbook, validate_workbook, get_dataset_summary
from Python.analysis import (
    prepare_data, calculate_kpis, category_summary, branch_summary,
    monthly_repayments, data_warnings,
)
from Python.report_builder import (
    build_management_report,
    build_management_pdf,
)   
from Python.insights import (generate_management_insights,insights_as_evidence,)
from Python.ai_report import build_evidence, ask_ai

st.set_page_config(
    page_title="Banking Risk Intelligence", page_icon="🏦",
    layout="wide", initial_sidebar_state="expanded",
)

st.markdown("""
<style>
:root {color-scheme: dark;}
.stApp, [data-testid="stAppViewContainer"] {
  background: radial-gradient(ellipse at 80% 0%, #162c44 0%, #0a1423 45%, #070e1a 100%);
  color: #e9f2ff;
}
[data-testid="stSidebar"] {background:#0b1727;border-right:1px solid #23384e;}
[data-testid="stHeader"] {background:transparent;}
.block-container {padding-top:2rem;max-width:1450px;}
h1,h2,h3,p,label {color:#e9f2ff;}
.hero {border:1px solid #27425c;background:linear-gradient(115deg,#142e46,#102035 65%,#15263a);
  border-radius:22px;padding:30px 34px;margin-bottom:22px;box-shadow:0 14px 45px #0004;}
.eyebrow {color:#57e2c4;font-size:12px;letter-spacing:2.5px;font-weight:750;}
.hero h1 {font-size:clamp(28px,3.5vw,47px);margin:8px 0;color:#f3f8ff;}
.hero p {color:#a9c0d5;margin:0;font-size:16px;}
.pill {display:inline-block;padding:7px 12px;border-radius:20px;background:#123e3c;
  border:1px solid #277c70;color:#7cf5d6;font-size:12px;margin-top:15px;}
.section-label {color:#9ab2ca;letter-spacing:1.6px;font-size:12px;font-weight:700;
  text-transform:uppercase;margin:12px 0;}
[data-testid="stMetric"] {background:#101f31;border:1px solid #28405a;border-radius:16px;padding:16px 18px;}
[data-testid="stMetricLabel"] {color:#a9c0d5;}
[data-testid="stMetricValue"] {color:#f4f9ff;font-size:clamp(18px,2vw,28px);}
[data-testid="stFileUploader"] {border:1px dashed #3e7c91;border-radius:18px;padding:14px;background:#102337;}
div.stButton > button[kind="primary"] {background:#16b99a;color:#061a1c;border:0;font-weight:700;}
[data-testid="stAlert"] {border-radius:12px;}
.smallnote {color:#8ca6bd;font-size:13px;}
</style>
""", unsafe_allow_html=True)

@st.cache_data(show_spinner=False)
def process_workbook(source_key: str, file_bytes: bytes | None, file_path: str | None):
    """Read and structurally validate the selected workbook."""
    from io import BytesIO
    source = BytesIO(file_bytes) if file_bytes is not None else Path(file_path)
    datasets = load_excel_workbook(source)
    result = validate_workbook(datasets)
    summary = get_dataset_summary(datasets)
    return datasets, result, summary

@st.cache_data(show_spinner=False)
def analyse_workbook(source_key: str, _datasets: dict):
    """Compute shared KPI evidence once per selected workbook."""
    analysis_data = prepare_data(_datasets)
    kpis = calculate_kpis(analysis_data)
    category_df = category_summary(analysis_data)
    branch_df = branch_summary(analysis_data)
    monthly_df = monthly_repayments(analysis_data)
    evidence = build_evidence(kpis, category_df, branch_df, monthly_df)
    warnings = data_warnings(analysis_data)
    return kpis, category_df, branch_df, monthly_df, evidence, warnings

with st.sidebar:
    st.markdown("### ◈ MERIDIAN")
    st.caption("FINANCIAL INTELLIGENCE SUITE")
    st.divider()
    selected_page = st.radio(
        "Navigation", ["01 · Data Intake", "02 · Financial Overview", "03 · Ask AI", "04 · Report Studio"],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**Workbook source**")
    uploaded = st.file_uploader("Upload cleaned workbook", type=["xlsx"], key="bank_workbook")
    use_default = st.checkbox(
        "Use local cleaned workbook", value=True,
        disabled=uploaded is not None,
        help="Uses the cleaned workbook configured in Python/config.py",
    )
    st.divider()
    st.caption("Only aggregated financial summaries are sent to local Ollama.")

source_key, file_bytes, file_path = None, None, None
if uploaded is not None:
    file_bytes = uploaded.getvalue()
    source_key = "upload:" + hashlib.sha256(file_bytes).hexdigest()
elif use_default:
    if DEFAULT_WORKBOOK.is_file():
        file_path = str(DEFAULT_WORKBOOK)
        stat = DEFAULT_WORKBOOK.stat()
        source_key = f"local:{file_path}:{stat.st_size}:{stat.st_mtime_ns}"
    else:
        st.warning(f"Local workbook not found: {DEFAULT_WORKBOOK}. Upload one from the sidebar.")

st.markdown("""<div class="hero"><div class="eyebrow">MERIDIAN / FINANCIAL INTELLIGENCE</div>
<h1>Banking Risk Intelligence</h1>
<p>From verified banking records to explainable financial decisions.</p>
<span class="pill">● Secure local analytics workspace</span></div>""", unsafe_allow_html=True)

if source_key is None:
    st.info("Choose a cleaned Excel workbook using the sidebar to begin.")
    st.stop()

try:
    datasets, result, summary = process_workbook(source_key, file_bytes, file_path)
except Exception as exc:
    st.error(f"Workbook could not be loaded: {exc}")
    st.stop()

if selected_page == "01 · Data Intake":
    st.markdown('<div class="section-label">01 / Data intake and validation</div>', unsafe_allow_html=True)
    st.markdown("**Required sheets:** " + " · ".join(REQUIRED_SHEETS))
    if result["is_valid"]:
        st.success("Workbook passed the configured structural validation checks.")
    else:
        st.error("Workbook failed validation.")
        for issue in result["errors"]:
            st.warning(str(issue))
    cols = st.columns(4)
    for col, sheet in zip(cols, REQUIRED_SHEETS):
        with col:
            st.metric(sheet.replace("_", " "), f"{summary[sheet]['rows']:,}",
                      f"{summary[sheet]['columns']} columns", delta_color="off")
    st.markdown('<div class="section-label">02 / Data explorer</div>', unsafe_allow_html=True)
    sheet = st.selectbox("Preview worksheet", REQUIRED_SHEETS)
    frame = datasets[sheet]
    st.dataframe(frame.head(30), use_container_width=True, hide_index=True)
    st.caption(f"Showing up to 30 of {len(frame):,} records")
    with st.expander("Detected columns"):
        st.code("\n".join(map(str, frame.columns)))
    st.info("Structural validation covers required sheets/columns, IDs and relationships. Financial and date checks are separate.")

else:
    if not result["is_valid"]:
        st.error("The workbook failed structural validation. Open Data Intake to review the errors.")
        st.stop()
    try:
        kpis, category_df, branch_df, monthly_df, financial_evidence, warnings = analyse_workbook(source_key, datasets)
    except Exception as exc:
        st.error(f"Financial analysis failed: {exc}")
        st.stop()

    if selected_page == "02 · Financial Overview":
        st.markdown("## 💹 Financial Overview")
        cards = [
            ("Total Customers", f"{kpis['Total Customers']:,}"),
            ("Total Loans", f"{kpis['Total Loans']:,}"),
            ("Total Loan Amount", f"₹{kpis['Total Loan Amount']/1e7:,.2f} Cr"),
            ("Approved Loan Amount", f"₹{kpis['Approved Loan Amount']/1e7:,.2f} Cr"),
            ("Repayments Received", f"₹{kpis['Total Repayments Received']/1e7:,.2f} Cr"),
            ("Recorded Outstanding", f"₹{kpis['Recorded Outstanding Amount']/1e7:,.2f} Cr"),
            ("Overdue Accounts", f"{kpis['Overdue Account Count']:,}"),
            ("High-Risk Accounts", f"{kpis['High-Risk Accounts']:,}"),
        ]
        for start in (0, 4):
            for col, (title, value) in zip(st.columns(4), cards[start:start + 4]):
                with col:
                    st.metric(title, value)
        st.caption("Cr = crore (10 million). Outstanding values cover sampled EMI records, not remaining loan principal.")
        st.markdown("### Approved Loan Value by Category")
        st.bar_chart(category_df.set_index("Loan_Type")["Approved Loan Amount"])
        st.markdown("### Recorded Overdue Amount by Branch")
        st.bar_chart(branch_df.set_index("Branch_Name")["Recorded Overdue Amount"])
        st.markdown("### Monthly Repayments Received")
        if monthly_df.empty:
            st.info("No dated repayments available for this reporting period.")
        else:
            st.line_chart(monthly_df.set_index("Month")["Received_As_Of"])
        with st.expander("Data quality and reporting notes"):
            for warning in warnings:
                st.warning(warning)

    elif selected_page == "03 · Ask AI":
        st.markdown("## 🤖 Meridian AI Assistant")
        st.caption("Ask questions based on calculated banking KPIs and aggregate summaries.")
        st.markdown("### Suggested questions")
        st.info("1. Which branch has the highest recorded overdue amount?\n\n"
                "2. Which loan category has the highest approved value?\n\n"
                "3. What percentage of represented loans are overdue?\n\n"
                "4. How many high-risk accounts are identified?\n\n"
                "5. What financial areas require management attention?")
        question = st.text_area("Ask a financial question", height=110,
                                placeholder="Which loan category has the highest approved value?")
        if st.button("Analyse with AI", type="primary"):
            if not question.strip():
                st.warning("Please enter a question.")
            else:
                with st.spinner("Analysing the calculated financial summaries..."):
                    try:
                        answer = ask_ai(question, financial_evidence)
                        st.session_state["last_ai_answer"] = answer
                        st.session_state["last_ai_question"] = question
                    except Exception as exc:
                        st.error(f"AI analysis failed: {exc}")
        if st.session_state.get("last_ai_answer"):
            st.markdown("### AI Analysis")
            st.markdown(st.session_state["last_ai_answer"])
        with st.expander("Data limitations"):
            for warning in warnings:
                st.warning(warning)
        # ====================================================
        # MANAGEMENT INSIGHTS
        # ====================================================

        st.divider()

        st.markdown("## 📊 Management Insights")

        st.caption(
            "Five evidence-based financial observations "
            "and practical management recommendations."
        )

        insights = generate_management_insights(
            kpis,
            category_df,
            branch_df,
            monthly_df,
        )

        for index, insight in enumerate(insights, start=1):

            with st.expander(
                f"{index}. {insight['title']}",
                expanded=index == 1
            ):

                st.markdown("**Finding**")
                st.write(insight["finding"])

                st.markdown("**Recommendation**")
                st.write(insight["recommendation"])

        st.markdown("### 🤖 AI Management Commentary")
        if st.button(
            "Generate AI Recommendations",
            type="primary",
            key="generate_insights"
        ):
            with st.spinner(
                "Generating management recommendations..."
            ):
                try:
                    evidence = insights_as_evidence(insights)
                    response = ask_ai(
                        question=(
                            "Explain the five verified findings and provide "
                            "practical management recommendations."
                        ),
                        evidence=evidence,
                        prompt_name="recommendations",
                    )
                    st.session_state["management_commentary"] = response
                except Exception as error:
                    st.error(
                        f"Unable to generate commentary: {error}"
                    )
        if st.session_state.get("management_commentary"):
            st.markdown(
                st.session_state["management_commentary"]
            )

    # ========================================================
    # Q22: REPORT STUDIO
    # ========================================================

    elif selected_page == "04 · Report Studio":

        st.markdown("## 📄 Meridian Report Studio")

        st.caption(
            "Generate professional financial management "
            "reports using validated banking data."
        )

        st.divider()

        # ----------------------------------------------------
        # REPORT CONFIGURATION
        # ----------------------------------------------------

        st.markdown("### Report Configuration")

        include_ai = st.checkbox(
            "Include available AI commentary",
            value=False
        )

        st.markdown("### Report Contents")

        st.info(
            "1. Executive Summary\n\n"
            "2. Financial KPIs\n\n"
            "3. Loan Portfolio Analysis\n\n"
            "4. Branch Performance\n\n"
            "5. Management Insights\n\n"
            "6. Recommendations\n\n"
            "7. Data Limitations"
        )

        st.divider()

        # ----------------------------------------------------
        # GENERATE MANAGEMENT INSIGHTS
        # ----------------------------------------------------

        report_insights = generate_management_insights(
            kpis,
            category_df,
            branch_df,
            monthly_df
        )

        st.markdown("### Management Insights Preview")

        for index, insight in enumerate(
            report_insights,
            start=1
        ):

            with st.expander(
                f"{index}. {insight['title']}"
            ):

                st.markdown("**Finding**")
                st.write(insight["finding"])

                st.markdown("**Recommendation**")
                st.write(insight["recommendation"])

        st.divider()

        # ----------------------------------------------------
        # GENERATE WORD AND PDF REPORTS
        # ----------------------------------------------------

        if st.button(
            "Generate Reports",
            type="primary"
        ):

            try:

                commentary = None

                if include_ai:
                    commentary = st.session_state.get(
                        "management_commentary"
                    )

                report_args = {
                    "kpis": kpis,
                    "insights": report_insights,
                    "category_df": category_df,
                    "branch_df": branch_df,
                    "commentary": commentary,
                    "analysis_date": "2026-12-01",
                }

                # Generate Word document
                word_bytes = build_management_report(
                    **report_args
                )

                # Generate PDF document
                pdf_bytes = build_management_pdf(
                    **report_args
                )

                # Store both reports in session state
                st.session_state["report_docx"] = word_bytes
                st.session_state["report_pdf"] = pdf_bytes

                # Associate reports with current workbook
                st.session_state["report_source_key"] = source_key

                st.success(
                    "Word and PDF reports generated successfully!"
                )

            except Exception as error:

                st.error(
                    f"Report generation failed: {error}"
                )

        # ----------------------------------------------------
        # DOWNLOAD BUTTONS
        # ----------------------------------------------------

        if (
            st.session_state.get("report_source_key") == source_key
            and st.session_state.get("report_docx")
            and st.session_state.get("report_pdf")
        ):

            st.markdown("### Download Your Reports")

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    label="⬇ Download Word (.docx)",
                    data=st.session_state["report_docx"],
                    file_name="Meridian_Banking_Management_Report.docx",
                    mime=(
                        "application/vnd.openxmlformats-officedocument."
                        "wordprocessingml.document"
                    ),
                    use_container_width=True
                )

            with col2:

                st.download_button(
                    label="⬇ Download PDF (.pdf)",
                    data=st.session_state["report_pdf"],
                    file_name="Meridian_Banking_Management_Report.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )

        st.divider()

        st.caption(
            "Financial results are based on synthetic data. "
            "Outstanding amounts represent sampled unpaid EMIs. "
            "Risk flags are indicators for review, "
            "not predictions of default."
        )