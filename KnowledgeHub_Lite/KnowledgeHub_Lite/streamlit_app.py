"""
KnowledgeHub Lite | Northstar Assurance

Backend:
    python -m uvicorn knowledgehub.api.main:app --reload

Frontend:
    python -m streamlit run streamlit_app.py

Demo-only role navigation.
Not authentication or RBAC.
"""

import os
from html import escape
from uuid import uuid4

import requests
import streamlit as st


# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="KnowledgeHub Lite | Claims Intelligence",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

API = os.getenv(
    "KNOWLEDGEHUB_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

TIMEOUT = (4, 120)


# ============================================================
# 2. DESIGN
# ============================================================

st.markdown("""
<style>

[data-testid="stApp"] {
    background: #f5f8fc;
    color: #13243c;
}

.block-container {
    max-width: 1350px;
    padding-top: 2rem;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: #0b1930;
}

/* Sidebar headings and labels */

[data-testid="stSidebar"] label,
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #ffffff !important;
}

/* Sidebar captions */

[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #cbd5e1 !important;
}

/* Sidebar radio options */

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    color: #ffffff !important;
}

/* Fix white dropdown visibility */

[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background: #ffffff !important;
    border: 1px solid #94a3b8 !important;
    border-radius: 10px !important;
}

/* Dark dropdown text */

[data-testid="stSidebar"] [data-baseweb="select"] * {
    color: #13243c !important;
    -webkit-text-fill-color: #13243c !important;
}

/* Sidebar buttons */

[data-testid="stSidebar"] button {
    border-radius: 10px;
}

/* General text */

h1, h2, h3 {
    color: #10233d;
}

/* Hero */

.kh-hero {
    padding: 30px;
    border-radius: 20px;
    background: linear-gradient(
        115deg,
        #0b1c36,
        #103653,
        #0b716f
    );
    margin-bottom: 25px;
}

.kh-hero h1 {
    color: white;
    margin: 0;
}

.kh-hero p {
    color: #c7d9e7;
    margin-top: 12px;
}

/* Metrics */

[data-testid="stMetric"] {
    background: white;
    border: 1px solid #e5ecf4;
    border-radius: 15px;
    padding: 15px;
}

/* Primary buttons */

[data-testid="stButton"] button[kind="primary"],
[data-testid="stFormSubmitButton"] button[kind="primary"] {
    background: #0d9488;
    color: white;
    border: none;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. HELPERS
# ============================================================

def page_header(title, subtitle):

    st.markdown(
        f"""
        <div class="kh-hero">
            <h1>{escape(title)}</h1>
            <p>{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def request_api(method, path, payload=None):

    try:

        response = requests.request(
            method,
            f"{API}{path}",
            json=payload,
            timeout=TIMEOUT
        )

        try:
            data = response.json()
        except ValueError:
            data = {"detail": response.text[:500]}

        if not response.ok:

            detail = (
                data.get("detail", data)
                if isinstance(data, dict)
                else data
            )

            return None, (
                f"HTTP {response.status_code}: {detail}"
            )

        return data, None

    except requests.exceptions.RequestException as e:

        return None, (
            f"API unavailable: {type(e).__name__}. "
            "Check whether FastAPI is running."
        )


def show_citations(citations):

    if not citations:
        st.info("No citations returned.")
        return

    for citation in citations:

        with st.expander(
            f"{citation.get('document_id')} | "
            f"{citation.get('chunk_id')}"
        ):

            st.write(
                "Source:",
                citation.get("source_type")
            )

            st.write(
                "Page:",
                citation.get("page")
            )


def show_list(title, items):

    st.markdown(f"**{title}**")

    if not items:
        st.caption("No items reported.")
        return

    for item in items:
        st.write(f"• {item}")


def show_review_decision(review):

    if not review:
        st.info("No reviewer decision recorded yet.")
        return

    decision = review.get("decision")

    if decision == "approve_for_processing":

        st.success("Approved for Processing")

    elif decision == "escalate":

        st.warning("Escalated for Further Review")

    elif decision == "request_information":

        st.info("Additional Information Requested")

    else:

        st.warning("Unknown review decision")

    st.write(
        "Reviewer:",
        review.get("reviewer_id")
    )

    st.write(
        "Notes:",
        review.get("notes")
    )


# ============================================================
# 4. SESSION STATE
# ============================================================

defaults = {
    "chat_messages": [],
    "tool_result": None,
    "assessment_result": None,
    "review_result": None,
    "status_result": None,
    "active_thread_id": ""
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value

if "chat_session_id" not in st.session_state:

    st.session_state["chat_session_id"] = (
        f"lite-{uuid4().hex}"
    )


# ============================================================
# 5. SIDEBAR AND ROLE SELECTION
# ============================================================

with st.sidebar:

    st.title("✦ KnowledgeHub Lite")

    st.caption("NORTHSTAR ASSURANCE")

    st.divider()

    role = st.selectbox(
        "Select Role",
        [
            "Claims Officer",
            "Claims Reviewer"
        ],
        key="user_role"
    )

    st.caption(
        "Demo-only role selection. Not authentication."
    )

    st.divider()

    if role == "Claims Officer":

        available_pages = [
            "Dashboard",
            "Knowledge Assistant",
            "Python Tools",
            "Multi-Agent Assessment",
            "Claim Status"
        ]

    else:

        available_pages = [
            "Dashboard",
            "Human Review"
        ]

    page = st.radio(
        "Workspace",
        available_pages,
        key="navigation_widget"
    )

    st.divider()

    st.caption("BACKEND")

    st.code(API, language=None)

    if st.button("Check API Connection"):

        health, error = request_api(
            "GET",
            "/health"
        )

        if error:
            st.error(error)
        else:
            st.success("API Online")

    st.divider()

    st.info(
        "Synthetic motor claims demonstration.\n\n"
        "All assessments are preliminary.\n\n"
        "Human review is required."
    )


# ============================================================
# 6. DASHBOARD
# ============================================================

if page == "Dashboard":

    page_header(
        "KnowledgeHub Lite",
        "AI-powered motor claims intelligence with "
        "grounded RAG, Gemini tools, multi-agent "
        "assessment and human review."
    )

    health, error = request_api(
        "GET",
        "/health"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "API",
        "Online" if not error else "Offline"
    )

    col2.metric("Specialists", "3")

    col3.metric("Supervisor", "Enabled")

    col4.metric("Review", "Human")

    st.subheader("Current Workspace")

    st.info(f"Selected role: **{role}**")

    if role == "Claims Officer":

        st.subheader("Claims Officer Features")

        col1, col2, col3 = st.columns(3)

        with col1:

            st.markdown("### Knowledge Assistant")

            st.write(
                "Ask questions using dense or hybrid retrieval "
                "with grounded answers and citations."
            )

        with col2:

            st.markdown("### Python Tools")

            st.write(
                "Use Gemini function calling to retrieve claims, "
                "check policy coverage and calculate estimates."
            )

        with col3:

            st.markdown("### Multi-Agent Assessment")

            st.write(
                "A LangGraph supervisor coordinates Claims, "
                "Policy and Repair specialists."
            )

        st.subheader("Claim Status Tracking")

        st.write(
            "Check existing assessments and reviewer decisions "
            "without creating duplicate assessments."
        )

        st.subheader("Quick Start")

        st.info(
            "Open Multi-Agent Assessment and enter CLM-1001. "
            "Use Claim Status to check an existing review."
        )

    else:

        st.subheader("Claims Reviewer Features")

        st.write(
            "Reviewers can inspect preliminary assessments "
            "and resume paused LangGraph workflows."
        )

        st.info(
            "Open Human Review and enter the assessment "
            "thread ID to record a review decision."
        )


# ============================================================
# 7. KNOWLEDGE ASSISTANT
# ============================================================

elif page == "Knowledge Assistant":

    page_header(
        "Knowledge Assistant",
        "Ask grounded questions about motor insurance "
        "policies and claim procedures."
    )

    with st.expander("Retrieval Settings"):

        col1, col2, col3 = st.columns(3)

        mode = col1.selectbox(
            "Retrieval Mode",
            ["hybrid", "dense"]
        )

        sources = col2.multiselect(
            "Document Types",
            ["policy", "sop", "historical_claim"],
            default=["policy", "sop"]
        )

        top_k = col3.slider(
            "Top K",
            1,
            8,
            5
        )

    for message in st.session_state["chat_messages"]:

        with st.chat_message(message["role"]):

            st.write(message["content"])

            if message.get("citations"):

                show_citations(
                    message["citations"]
                )

    question = st.chat_input(
        "Ask a question about motor insurance..."
    )

    if question:

        st.session_state["chat_messages"].append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):

            with st.spinner("Retrieving evidence..."):

                data, error = request_api(
                    "POST",
                    "/ask",
                    {
                        "question": question,
                        "source_types": sources or None,
                        "top_k": top_k,
                        "retrieval_mode": mode,
                        "session_id": st.session_state[
                            "chat_session_id"
                        ]
                    }
                )

            if error:

                st.error(error)

            else:

                answer = data.get(
                    "answer",
                    "No answer returned."
                )

                st.write(answer)

                if data.get("abstained"):

                    st.warning(
                        "Insufficient evidence."
                    )

                citations = data.get(
                    "citations",
                    []
                )

                show_citations(citations)

                st.session_state["chat_messages"].append({
                    "role": "assistant",
                    "content": answer,
                    "citations": citations
                })


# ============================================================
# 8. PYTHON TOOLS
# ============================================================

elif page == "Python Tools":

    page_header(
        "Gemini Function Calling",
        "Gemini selects registered Python tools. "
        "Business calculations remain deterministic."
    )

    st.info(
        "Available tools: Claim Details, Policy Coverage, "
        "Repair Estimate and Knowledge Search."
    )

    with st.form("tool_form"):

        question = st.text_area(
            "Enter your request",
            value=(
                "Calculate the repair estimate for "
                "minor windscreen damage to a sedan"
            )
        )

        run = st.form_submit_button(
            "Run Tool Agent",
            type="primary"
        )

    if run:

        with st.spinner("Executing tool agent..."):

            data, error = request_api(
                "POST",
                "/tools/ask",
                {"question": question}
            )

        if error:

            st.error(error)

        else:

            st.session_state["tool_result"] = data

    data = st.session_state["tool_result"]

    if data:

        st.subheader("Agent Response")

        answer = data.get("answer", "")

        if isinstance(answer, str):

            st.write(answer)

        elif isinstance(answer, list):

            for block in answer:

                if (
                    isinstance(block, dict)
                    and block.get("type") == "text"
                ):
                    st.write(block.get("text", ""))

        else:

            st.write(answer)

        col1, col2 = st.columns(2)

        col1.metric(
            "Model Steps",
            data.get("steps", 0)
        )

        col2.metric(
            "Tool Calls",
            data.get("tool_calls", 0)
        )

        st.subheader("Tool Execution Logs")

        logs = data.get("tool_logs", [])

        if logs:

            st.dataframe(
                logs,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("No tools were called.")


# ============================================================
# 9. MULTI-AGENT ASSESSMENT
# ============================================================

elif page == "Multi-Agent Assessment":

    page_header(
        "Supervisor Multi-Agent Assessment",
        "Claims, Policy and Repair specialists collaborate "
        "to prepare a preliminary claim assessment."
    )

    with st.form("assessment_form"):

        claim_id = st.text_input(
            "Claim ID",
            value="CLM-1001"
        ).strip()

        run = st.form_submit_button(
            "Run Assessment",
            type="primary"
        )

    if run:

        if not claim_id:

            st.warning("Enter a claim ID.")

        else:

            with st.spinner(
                "Checking claim and running assessment..."
            ):

                data, error = request_api(
                    "POST",
                    f"/claims/{claim_id}/assess"
                )

            if error:

                st.error(error)

            else:

                st.session_state["assessment_result"] = data

                st.session_state["active_thread_id"] = (
                    data.get("thread_id") or ""
                )

                st.session_state["review_result"] = None

    data = st.session_state["assessment_result"]

    if data:

        status = data.get("status")

        # Existing assessment notification

        if data.get("existing"):

            st.info(
                "An assessment already exists for this claim. "
                "No duplicate assessment was created."
            )

        # Workflow status

        if status == "processing":

            st.warning(
                "Assessment is currently being processed."
            )

        elif status == "reviewing":

            st.warning(
                "Human review is currently being processed."
            )

        elif status == "review_completed":

            st.success(
                "This assessment has already been reviewed."
            )

            st.subheader("Recorded Reviewer Decision")

            show_review_decision(
                data.get("reviewer_decision")
            )

        elif status == "awaiting_human_review":

            st.info(
                "Assessment completed. "
                "Workflow is awaiting human review."
            )

        assessment = data.get("assessment") or {}

        policy = assessment.get("policy_result") or {}

        policy_agent = (
            assessment.get("policy_finding") or {}
        )

        repair_agent = (
            assessment.get("repair_finding") or {}
        )

        policy_finding = (
            policy_agent.get("finding") or {}
        )

        repair_finding = (
            repair_agent.get("finding") or {}
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Claim",
            assessment.get(
                "claim_id",
                data.get("claim_id", "N/A")
            )
        )

        col2.metric(
            "Coverage",
            policy.get("coverage_result", "Unknown")
        )

        total = repair_finding.get("total")

        col3.metric(
            "Repair Estimate",
            f"₹{total:,.0f}"
            if isinstance(total, (int, float))
            else "N/A"
        )

        st.subheader("Preliminary Recommendation")

        st.warning(
            assessment.get(
                "recommendation",
                "Human review required"
            )
        )

        st.caption(
            "Thread ID: "
            + str(data.get("thread_id") or "Not assigned")
        )

        tab1, tab2, tab3 = st.tabs([
            "Claims",
            "Policy",
            "Repair"
        ])

        with tab1:

            st.subheader("Claim Information")

            st.write(
                "Claim ID:",
                assessment.get("claim_id")
            )

            st.write(
                "Claim Status:",
                assessment.get("claim_status")
            )

            show_list(
                "Missing Information",
                assessment.get(
                    "missing_information",
                    []
                )
            )

        with tab2:

            st.subheader("Policy Analysis")

            show_list(
                "Applicable Clauses",
                policy_finding.get(
                    "applicable_clauses",
                    []
                )
            )

            show_list(
                "Conflicts",
                policy_finding.get(
                    "conflicts",
                    []
                )
            )

            show_list(
                "Uncertainty",
                policy_finding.get(
                    "uncertainty",
                    []
                )
            )

            show_citations(
                policy_agent.get("citations", [])
            )

        with tab3:

            st.subheader("Repair Estimate")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Parts",
                f"₹{repair_finding.get('parts', 0):,.0f}"
            )

            col2.metric(
                "Labour",
                f"₹{repair_finding.get('labour', 0):,.0f}"
            )

            col3.metric(
                "Tax",
                f"₹{repair_finding.get('tax', 0):,.0f}"
            )

            st.write(
                repair_finding.get(
                    "explanation",
                    ""
                )
            )

            line_items = repair_finding.get(
                "line_items",
                []
            )

            if line_items:

                st.dataframe(
                    line_items,
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info("No repair line items available.")


# ============================================================
# 10. CLAIM STATUS
# ============================================================

elif page == "Claim Status":

    page_header(
        "Claim Status",
        "Check existing assessments and human-review "
        "decisions without creating duplicate workflows."
    )

    st.info(
        "Enter a claim ID to retrieve its stored "
        "assessment and reviewer decision."
    )

    with st.form("claim_status_form"):

        claim_id = st.text_input(
            "Enter Claim ID",
            value="CLM-1001"
        ).strip()

        check = st.form_submit_button(
            "Check Claim Status",
            type="primary"
        )

    if check:

        if not claim_id:

            st.warning("Enter a claim ID.")

        else:

            with st.spinner("Checking claim status..."):

                data, error = request_api(
                    "GET",
                    f"/claims/{claim_id}/status"
                )

            if error:

                st.session_state["status_result"] = None
                st.error(error)

            else:

                st.session_state["status_result"] = data

    data = st.session_state["status_result"]

    if data:

        st.subheader("Assessment Details")

        col1, col2 = st.columns(2)

        col1.metric(
            "Claim ID",
            data.get("claim_id", "N/A")
        )

        col2.metric(
            "Assessment Status",
            data.get("status", "Unknown")
        )

        st.write(
            "Thread ID:",
            data.get("thread_id")
        )

        st.write(
            "Last Updated:",
            data.get("updated_at", "N/A")
        )

        status = data.get("status")

        if status == "awaiting_human_review":

            st.warning(
                "This assessment is awaiting human review."
            )

        elif status == "processing":

            st.info(
                "This assessment is currently being processed."
            )

        elif status == "reviewing":

            st.info(
                "Human review is currently in progress."
            )

        elif status == "review_completed":

            st.success(
                "Human review has been completed."
            )

        st.subheader("Reviewer Decision")

        show_review_decision(
            data.get("reviewer_decision")
        )

        with st.expander("View Preliminary Assessment"):

            assessment = data.get("assessment")

            if assessment:

                st.json(assessment)

            else:

                st.info(
                    "No preliminary assessment available."
                )


# ============================================================
# 11. HUMAN REVIEW
# ============================================================

elif page == "Human Review":

    page_header(
        "Human Review",
        "Resume a paused LangGraph workflow using "
        "a human reviewer decision."
    )

    st.warning(
        "Demo mode only. Reviewer identity is not "
        "authenticated. No claim settlement occurs."
    )

    with st.form("human_review_form"):

        thread_id = st.text_input(
            "Assessment Thread ID",
            value=st.session_state.get(
                "active_thread_id",
                ""
            )
        ).strip()

        reviewer_id = st.text_input(
            "Reviewer ID",
            value="reviewer_demo"
        ).strip()

        decision = st.selectbox(
            "Review Decision",
            [
                "escalate",
                "request_information",
                "approve_for_processing"
            ]
        )

        notes = st.text_area(
            "Reviewer Notes",
            value=""
        )

        confirmed = st.checkbox(
            "I confirm this is a synthetic review decision."
        )

        submit = st.form_submit_button(
            "Submit Review",
            type="primary"
        )

    if submit:

        if not confirmed:

            st.warning(
                "Please confirm the review decision."
            )

        elif not thread_id:

            st.error(
                "A valid thread ID is required."
            )

        elif not reviewer_id:

            st.error(
                "Reviewer ID is required."
            )

        else:

            payload = {
                "thread_id": thread_id,
                "decision": decision,
                "reviewer_id": reviewer_id,
                "notes": notes
            }

            with st.spinner(
                "Resuming LangGraph checkpoint..."
            ):

                data, error = request_api(
                    "POST",
                    "/claims/review",
                    payload
                )

            if error:

                st.error(error)

            else:

                st.session_state["review_result"] = data

    result = st.session_state["review_result"]

    if result:

        st.success(
            "Human review completed successfully."
        )

        st.write(
            "Status:",
            result.get("status")
        )

        st.write(
            "Thread ID:",
            result.get("thread_id")
        )

        st.subheader("Reviewer Decision")

        review = result.get(
            "reviewer_decision",
            {}
        )

        show_review_decision(review)

        st.json(review)


# ============================================================
# 12. FOOTER
# ============================================================

st.divider()

st.caption(
    "KnowledgeHub Lite | Northstar Assurance | "
    "Synthetic Data | Human Review Required"
)