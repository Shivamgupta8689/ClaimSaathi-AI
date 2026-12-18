# ClaimSaathi AI

A portfolio MVP for explaining health-insurance claim rejections, checking uploaded policy wording, creating document checklists, drafting appeals, and tracking user-entered progress.

## Important scope and safety
- This is an educational prototype, not an insurer, broker, lawyer, doctor, or claims adjudicator.
- It does not determine legal validity, guarantee reimbursement, or submit appeals to insurers.
- AI outputs are drafts for user review. Important/uncertain cases should be reviewed by a qualified insurance professional.
- Use synthetic documents for demos. Do not upload real medical/insurance documents unless you understand the privacy implications and have consent.
- Gemini API calls send the text you choose to process to Google. Review Google's current terms and data controls before using sensitive data.
- The app stores claim metadata locally in SQLite and policy chunks in a local Chroma database. This starter does not include production-grade authentication, encryption-at-rest, audit logging, or multi-user isolation.

## Requirements
- Python 3.10+
- Google AI Studio API key: https://aistudio.google.com/apikey
- Optional: Tesseract OCR installed locally for scanned PDFs/images.
- Optional: Poppler may be needed by some PDF OCR workflows; this starter uses pypdf text extraction and OCR for images.

## Setup
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Check the current Gemini model list and use a model ID available to your API key. The default in this template is `gemini-2.5-flash-lite`; change `GEMINI_MODEL` if needed.

## Run
```bash
streamlit run app.py
```

## Features
1. Claim workspace with local SQLite persistence.
2. Upload rejection letters and policy documents (PDF, DOCX, TXT, PNG, JPG).
3. Extract text (PDF/DOCX/TXT; OCR for images if Tesseract is installed).
4. Index policy text in ChromaDB and retrieve relevant clauses.
5. Gemini-powered rejection explanation with retrieved evidence.
6. Evidence-aware missing-document checklist (AI suggestions; user must verify).
7. Appeal letter draft with evidence references.
8. Claim timeline with manually updated status.
9. Prevention checklist based on uploaded policy wording.
10. Basic evaluation page with a human-review CSV template.

## Project structure
```text
ClaimSaathi-AI/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── config.py
├── database.py
├── document_processor.py
├── gemini_engine.py
├── rag_engine.py
├── claim_workflows.py
├── evaluation.py
├── sample_data/
│   ├── demo_policy.txt
│   └── demo_rejection_letter.txt
└── uploads/.gitkeep
```

## Evaluation
Use the Evaluation page to export a blank test-case CSV. Have an insurance professional independently label the cases, then enter observed results. Do not report fabricated accuracy, safety, or acceptance percentages.

## Deployment
For a public demo, use Streamlit Community Cloud or another host only with a secure secrets manager. Never commit `.env`, real documents, or API keys. ChromaDB and SQLite are local prototype storage; choose managed, access-controlled storage before multi-user production use.
