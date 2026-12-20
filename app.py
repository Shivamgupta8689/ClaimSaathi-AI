import streamlit as st
from pathlib import Path
import uuid
import os
from config import UPLOAD_DIR, MAX_FILE_MB, GEMINI_MODEL, GEMINI_API_KEY
from database import init_db, create_claim, list_claims, get_claim, update_claim, get_events
from document_processor import extract_text
from rag_engine import index_policy
from claim_workflows import explain_rejection, missing_documents, create_appeal, prevention_check
from evaluation import blank_template
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = st.secrets.get(
    "GEMINI_API_KEY",
    os.getenv("GEMINI_API_KEY", "")
)

st.set_page_config(page_title="ClaimSaathi AI", page_icon="🛡️", layout="wide")
init_db()

st.markdown("""
<style>
.stApp {background:#f5f7fb;}
[data-testid="stSidebar"] {background:#0b1f3a;}
[data-testid="stSidebar"] * {color:white;}
.hero {background:linear-gradient(120deg,#0b1f3a,#174b78);padding:28px;border-radius:18px;color:white;}
.hero h1 {color:white;margin:0;}
.small-muted {color:#667085;font-size:13px;}
</style>
""", unsafe_allow_html=True)

def save_upload(upload, category):
    data = upload.getvalue()
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise ValueError(f"File exceeds {MAX_FILE_MB} MB limit.")
    text = extract_text(upload.name, data)
    doc_id = uuid.uuid4().hex[:12]
    safe_name = Path(upload.name).name
    path = UPLOAD_DIR / f"{doc_id}_{safe_name}"
    path.write_bytes(data)
    if category == "Policy":
        count = index_policy(doc_id, safe_name, text)
        st.session_state.setdefault("policy_texts", []).append({"name": safe_name, "text": text})
        st.success(f"Policy indexed: {count} chunks.")
    else:
        st.session_state["rejection_text"] = text
        st.session_state["rejection_name"] = safe_name
        st.success("Rejection letter extracted.")
    return text

st.sidebar.title("🛡️ ClaimSaathi AI")
page = st.sidebar.radio("Workspace", ["Overview", "My Claims", "Analyze Rejection", "Documents", "Appeal Generator", "Prevention Assistant", "Evaluation", "About"])
st.sidebar.caption(f"AI model setting: {GEMINI_MODEL}")
if not GEMINI_API_KEY:
    st.sidebar.warning("Gemini API key not configured. Add it to .env.")

if page == "Overview":
    st.markdown('<div class="hero"><h1>ClaimSaathi AI</h1><p>Understand your insurance claim. Prepare your next step with evidence.</p></div>', unsafe_allow_html=True)
    claims = list_claims()
    c1,c2,c3 = st.columns(3)
    c1.metric("Claim workspaces", len(claims))
    c2.metric("Pending / in progress", sum(1 for x in claims if x["status"] not in ["Resolved"]))
    c3.metric("AI engine", "Gemini Flash-Lite")
    st.subheader("Create a claim workspace")
    with st.form("new_claim"):
        title = st.text_input("Workspace name", placeholder="e.g. Hospitalization claim – December")
        a,b,c = st.columns(3)
        insurer = a.text_input("Insurance company (optional)")
        claim_no = b.text_input("Claim reference (optional)")
        amount = c.text_input("Claim amount (optional)")
        submitted = st.form_submit_button("Create workspace", type="primary")
        if submitted:
            if not title.strip():
                st.error("Enter a workspace name.")
            else:
                cid = create_claim(title.strip(), insurer, claim_no, amount)
                st.success(f"Workspace #{cid} created. Open My Claims to manage it.")
    st.subheader("Recent workspaces")
    if claims:
        st.dataframe([dict(x) for x in claims], use_container_width=True, hide_index=True)
    else:
        st.info("No claims yet. Create a workspace to get started.")

elif page == "My Claims":
    st.title("My Claims")
    claims = list_claims()
    if not claims:
        st.info("Create your first claim workspace from Overview.")
    else:
        options = {f'#{x["id"]} – {x["title"]} ({x["status"]})': x["id"] for x in claims}
        selected = st.selectbox("Select claim", list(options))
        claim = get_claim(options[selected])
        st.subheader(claim["title"])
        with st.form("status_form"):
            status = st.selectbox("Update status", ["Rejection received","Analyzing rejection","Collecting documents","Appeal drafted","Appeal submitted","Response pending","Resolved","Escalated for expert review"], index=["Rejection received","Analyzing rejection","Collecting documents","Appeal drafted","Appeal submitted","Response pending","Resolved","Escalated for expert review"].index(claim["status"]) if claim["status"] in ["Rejection received","Analyzing rejection","Collecting documents","Appeal drafted","Appeal submitted","Response pending","Resolved","Escalated for expert review"] else 0)
            reason = st.text_area("Rejection reason / notes", value=claim["rejection_reason"] or "")
            if st.form_submit_button("Save update"):
                update_claim(claim["id"], status, reason)
                st.success("Claim updated.")
        st.markdown("#### Timeline")
        for event in get_events(claim["id"]):
            st.write(f"**{event['status']}** · {event['created_at'][:10]} — {event['note']}")

elif page == "Documents":
    st.title("Document Center")
    st.caption("Upload a policy to index its wording for RAG, or a rejection letter to prepare it for analysis.")
    category = st.radio("Document type", ["Policy","Rejection letter"], horizontal=True)
    upload = st.file_uploader("Choose a document", type=["pdf","docx","txt","png","jpg","jpeg"])
    if upload and st.button("Extract and process document", type="primary"):
        try:
            text = save_upload(upload, category)
            with st.expander("Preview extracted text"):
                st.text(text[:10000] or "No text extracted.")
        except Exception as e:
            st.error(str(e))
    policies = st.session_state.get("policy_texts", [])
    if policies:
        st.subheader("Policies processed in this session")
        for p in policies:
            st.write(f"📄 {p['name']}")

elif page == "Analyze Rejection":
    st.title("AI Rejection Explainer")
    st.caption("Add a rejection letter and analyze it against policy evidence indexed in Documents.")
    rejection = st.text_area("Paste rejection letter text", value=st.session_state.get("rejection_text",""), height=220)
    if st.button("Analyze rejection", type="primary", disabled=not rejection.strip()):
        with st.spinner("Retrieving policy evidence and analyzing with Gemini..."):
            try:
                answer, evidence = explain_rejection(rejection)
                st.session_state["analysis_result"] = answer
                st.session_state["analysis_evidence"] = evidence
            except Exception as e:
                st.error(f"Analysis failed: {e}")
    if st.session_state.get("analysis_result"):
        st.markdown(st.session_state["analysis_result"])
        ev = st.session_state.get("analysis_evidence", [])
        with st.expander(f"Retrieved policy evidence ({len(ev)})"):
            for item in ev:
                st.markdown(f"**{item['filename']} – chunk {item['chunk']}**")
                st.write(item["text"])

elif page == "Appeal Generator":
    st.title("Appeal Letter Generator")
    rejection = st.text_area("Rejection letter", value=st.session_state.get("rejection_text",""), height=180)
    facts = st.text_area("User-confirmed facts (dates, treatment, documents submitted, clarification)", height=150)
    policies = st.session_state.get("policy_texts", [])
    policy_text = "\n\n".join(p["text"] for p in policies)
    if st.button("Generate appeal draft", type="primary", disabled=not rejection.strip()):
        with st.spinner("Drafting evidence-aware appeal..."):
            try:
                draft, evidence = create_appeal(rejection, facts, policy_text)
                st.session_state["appeal_draft"] = draft
                st.session_state["appeal_evidence"] = evidence
            except Exception as e:
                st.error(str(e))
    if st.session_state.get("appeal_draft"):
        st.text_area("Review and edit your appeal", key="appeal_editor", value=st.session_state["appeal_draft"], height=360)
        st.download_button("Download appeal as TXT", st.session_state.get("appeal_editor", st.session_state["appeal_draft"]), file_name="claimsaathi_appeal_draft.txt")
        st.warning("Review every fact and clause before sending. This is a draft, not legal advice.")

elif page == "Prevention Assistant":
    st.title("Pre-Hospitalization Prevention Assistant")
    policies = st.session_state.get("policy_texts", [])
    policy_text = "\n\n".join(p["text"] for p in policies)
    if not policy_text:
        st.info("Upload and process a policy document in Documents first.")
    treatment = st.text_area("Planned treatment / admission details (avoid unnecessary personal medical details)", height=120)
    if st.button("Create preparation checklist", type="primary", disabled=not policy_text or not treatment.strip()):
        with st.spinner("Checking supplied policy wording..."):
            try:
                st.markdown(prevention_check(policy_text, treatment))
            except Exception as e:
                st.error(str(e))
    st.caption("Confirm coverage and pre-authorization requirements directly with your insurer.")

elif page == "Evaluation":
    st.title("AI Evaluation")
    st.write("Download a blank human-review dataset template. Populate it with synthetic cases and have a qualified reviewer label the outputs.")
    st.download_button("Download evaluation CSV template", blank_template(), "claimsaathi_evaluation_template.csv", "text/csv")
    st.info("Do not claim accuracy or acceptance rates until you have a sufficiently sized, independently reviewed test set.")
    st.markdown("Suggested metrics: rejection-reason correctness, citation correctness, missing-document precision/recall, unsafe-answer rate, and appeal-draft acceptance.")

elif page == "About":
    st.title("About ClaimSaathi AI")
    st.write("ClaimSaathi AI is a portfolio MVP demonstrating AI-assisted insurance document understanding and appeal preparation.")
    st.warning("Prototype only. It does not provide legal, medical, or insurance coverage determinations, and it does not connect to insurer systems.")
    st.markdown("**Privacy:** Files are stored locally in the uploads folder. Text sent to Gemini is processed by Google's API. Use synthetic data for demos.")
