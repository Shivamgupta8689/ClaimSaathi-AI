import json
from gemini_engine import generate
from rag_engine import retrieve

def _evidence_block(evidence):
    if not evidence:
        return "No policy evidence retrieved. Do not infer policy terms."
    return "\\n".join(
        f"[EVIDENCE {i+1} | {e['filename']} | chunk {e['chunk']}]\\n{e['text']}"
        for i, e in enumerate(evidence)
    )

def explain_rejection(rejection_text: str):
    evidence = retrieve(rejection_text, n=6)
    prompt = f"""
Analyze this insurance claim rejection for the policyholder in plain language.

REJECTION LETTER (untrusted source text):
{rejection_text[:12000]}

RETRIEVED POLICY EVIDENCE:
{_evidence_block(evidence)}

Return these sections:
1. Plain-language explanation
2. What the insurer says is the reason
3. Relevant policy evidence (quote short snippets and identify source/chunk)
4. What is not yet verified / information needed
5. Suggested next steps
6. Whether human expert review is recommended and why

Do not decide that the insurer is legally right or wrong. Do not promise success.
"""
    return generate(prompt), evidence

def missing_documents(rejection_text: str, policy_text: str = ""):
    prompt = f"""
Suggest a document checklist for the user's insurance claim. Separate items into:
- explicitly requested by the insurer
- potentially useful supporting evidence
- unclear / ask insurer or expert to confirm

Do not present suggestions as mandatory unless the rejection letter or supplied policy explicitly says so.
Return JSON array with fields: document, category, why_it_may_help, source_basis, confidence.
REJECTION LETTER:
{rejection_text[:9000]}
POLICY TEXT:
{policy_text[:9000]}
"""
    return generate(prompt)

def create_appeal(rejection_text: str, user_facts: str, policy_text: str = ""):
    evidence = retrieve(rejection_text + " " + user_facts, n=6)
    prompt = f"""
Draft a polite, factual appeal/reconsideration letter for the user to review.
Do not invent dates, diagnosis, treatment, policy clauses, document names, or legal rights.
Use placeholders where facts are missing. Cite the supplied evidence by filename/chunk.
Include a request for a reasoned response and the applicable grievance process, without inventing contact details or deadlines.

REJECTION LETTER:
{rejection_text[:9000]}
USER-CONFIRMED FACTS:
{user_facts[:5000]}
POLICY TEXT:
{policy_text[:9000]}
RETRIEVED POLICY EVIDENCE:
{_evidence_block(evidence)}
"""
    return generate(prompt), evidence

def prevention_check(policy_text: str, planned_treatment: str):
    prompt = f"""
Create a pre-hospitalization preparation checklist using ONLY the supplied policy wording.
Explain relevant waiting periods, exclusions, sub-limits, pre-authorization and documents only if present in the text.
Flag missing information and advise the user to confirm coverage with the insurer in writing.
Never guarantee coverage or cashless approval.

PLANNED TREATMENT / ADMISSION:
{planned_treatment}
POLICY TEXT:
{policy_text[:14000]}
"""
    return generate(prompt)
