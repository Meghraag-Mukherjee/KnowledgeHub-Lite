# KnowledgeHub Lite

**A synthetic motor-insurance claims assistant for Northstar Assurance**

KnowledgeHub Lite is a compact, interview-friendly AI application that combines grounded policy question answering, Gemini function calling, a LangGraph multi-agent preliminary assessment, and human review. It uses **synthetic demonstration data** and does not settle or pay claims.

> **Scope:** This is the smaller individual project, separate from the full KnowledgeHub V2. Advanced knowledge graphs, MCP, advanced reranking, and complex multi-agent workflows are deliberately out of scope.

## Features

- **Knowledge Assistant:** RAG over motor-policy and SOP PDFs with citations, dense or hybrid (dense + BM25) retrieval, reciprocal rank fusion (RRF), document-type filters, and basic conversation context.
- **Python Tools:** Gemini function calling for claim lookup, policy coverage, deterministic repair estimates, and knowledge search.
- **Multi-Agent Assessment:** LangGraph supervisor coordinating Claims, Policy, and Repair specialists to produce a preliminary assessment.
- **Human Review:** Paused workflow resumed with one of `approve_for_processing`, `escalate`, or `request_information`.
- **Claim Status:** SQLite-backed lookup of tracked assessment and reviewer decision; repeated assessment requests for a tracked claim return its existing record instead of creating another.
- **Streamlit UI and FastAPI:** Separate Claims Officer and Claims Reviewer demo navigation.

**Important limitations:** Role selection in Streamlit is not authentication or authorization. A review decision of `approve_for_processing` is not claim settlement. The `request_information` decision is recorded, but submitting additional evidence and reassessing it are not yet implemented.

## Technology

| Layer | Implementation |
| --- | --- |
| UI | Streamlit |
| API | FastAPI, Pydantic |
| LLM and embeddings | Google Gemini (`gemini-3.5-flash-lite` and `gemini-embedding-001` in the configured environment) |
| Retrieval | ChromaDB, dense search, BM25, RRF |
| Orchestration | LangGraph |
| Business logic | Python tools and synthetic JSON data |
| Persistence | SQLite for workflow checkpoints and claim status |

## Project layout

```text
KnowledgeHub_Lite/
├── .env.example
├── .gitignore
├── requirements.txt
├── streamlit_app.py
├── data/
│   ├── raw/
│   │   ├── policies/           # Policy PDFs
│   │   ├── sops/               # SOP PDFs
│   │   └── historical_claims/  # Synthetic historical PDFs
│   ├── synthetic_db/           # claims, policies, coverage rules, rate card JSON
│   └── metadata/
├── src/knowledgehub/
│   ├── agents/
│   ├── api/
│   │   ├── main.py
│   │   └── claim_status_store.py
│   ├── config/
│   ├── ingestion/
│   ├── memory/
│   ├── observability/
│   ├── rag/
│   ├── retrieval/
│   ├── tools/
│   └── workflows/multiagent_graph.py
└── tests/
```

Generated Chroma indexes, SQLite files, logs, caches, and virtual environments are intentionally not part of the source repository. Some optional development/test modules may have been moved to an external backup during Lite cleanup.

## Local setup (Windows PowerShell)

1. Open a terminal at the `KnowledgeHub_Lite` root.
2. Create and activate a virtual environment if needed:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and supply the required Gemini API credentials and other settings listed in that example. **Never commit `.env` or real keys.**
4. Set the package path:

```powershell
$env:PYTHONPATH = "src"
```

5. **Prepare the vector index before using RAG.** The generated `chroma_db/` directory is normally excluded from Git. Run the ingestion/indexing entry point in `src/knowledgehub/ingestion/pipeline.py` according to its current callable interface, using `data/raw/` as input. Confirm the configured Chroma path and collection match `src/knowledgehub/config/settings.py`. Do not assume the vector index exists in a fresh clone.

6. Start the backend in terminal 1:

```powershell
$env:PYTHONPATH = "src"
python -m uvicorn knowledgehub.api.main:app --reload
```

7. Start the UI in terminal 2:

```powershell
$env:PYTHONPATH = "src"
python -m streamlit run streamlit_app.py
```

- UI: <http://localhost:8501>
- API documentation: <http://127.0.0.1:8000/docs>
- Health: <http://127.0.0.1:8000/health>

**Remote VM:** Bind and expose the appropriate interface/port only within your authorized environment; protect credentials and avoid exposing this unauthenticated demo publicly.

## Using the UI

### Claims Officer

1. **Dashboard:** Confirm API connectivity.
2. **Knowledge Assistant:** Choose `dense` or `hybrid`, document types (`policy`, `sop`, `historical_claim`), and `top_k` (1–8). Ask a question and inspect cited chunks. Selecting a restricted document type in the UI does not grant access.
3. **Python Tools:** Ask for claim details or a repair estimate. Inspect the tool execution logs.
4. **Multi-Agent Assessment:** Enter a valid claim ID, such as `CLM-1001`. The supervisor prepares a preliminary report, which pauses for human review and returns a thread ID.
5. **Claim Status:** Look up a tracked claim ID to see its assessment status, thread ID, and saved reviewer decision.

### Claims Reviewer

1. Select **Claims Reviewer** in the sidebar.
2. Open **Human Review**. Use the assessment thread ID (auto-filled if created in the same Streamlit session).
3. Enter a demo reviewer ID, choose `approve_for_processing`, `escalate`, or `request_information`, add notes, confirm, and submit.
4. Verify the returned `review_completed` status and `reviewer_decision` JSON.

The reviewer role selector only changes visible pages. Backend identity verification and role-based access control are not implemented.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Health check |
| POST | `/ask` | Grounded RAG question |
| POST | `/tools/ask` | Gemini tool-calling request |
| POST | `/claims/{claim_id}/assess` | Create or retrieve a tracked assessment |
| GET | `/claims/{claim_id}/status` | Retrieve stored assessment/review status |
| POST | `/claims/review` | Resume paused LangGraph review |

### Example request: RAG

```json
{
  "question": "What is comprehensive motor insurance?",
  "source_types": ["policy", "sop"],
  "top_k": 5,
  "retrieval_mode": "hybrid",
  "session_id": "demo-session"
}
```

### Example request: Human review

```json
{
  "thread_id": "<thread-id-from-assessment>",
  "decision": "escalate",
  "reviewer_id": "reviewer_demo",
  "notes": "Requires additional policy verification"
}
```

## Example end-to-end demo

1. Ask: **“What is comprehensive motor insurance?”** Check that citations support the answer.
2. Use Python Tools: **“Get details of claim CLM-1001.”**
3. Assess `CLM-1001`; inspect Claims, Policy, and Repair tabs and note the thread ID.
4. Switch to Claims Reviewer and submit `approve_for_processing` for that thread.
5. Switch back to Claims Officer and check **Claim Status** for `CLM-1001`.
6. Run the assessment request again and verify that the existing thread is returned rather than creating a duplicate.

In a previously tested synthetic scenario, minor windscreen damage to a sedan produced an indicative estimate of **₹10,089** (parts ₹7,050, labour ₹1,500, tax ₹1,539). Treat this as a dataset-specific demonstration value, not a universal insurance estimate.

## Testing

Recommended smoke tests:

- `/health` returns a healthy response.
- Policy question returns a grounded answer with relevant citations; unsupported questions abstain rather than inventing facts.
- Tool agent retrieves `CLM-1001` and handles invalid claim IDs without fabrication.
- Repair estimate matches the deterministic rate card.
- Assessment creates a thread awaiting human review.
- Repeating an assessment for a tracked claim returns the existing record/thread.
- Review submission stores the selected decision; resubmitting the same completed thread is rejected.
- Claim Status still shows the decision after restarting FastAPI.

If your retained tests are compatible with the Lite code, run from the project root:

```powershell
$env:PYTHONPATH = "src"
python -m pytest tests -q
```

Some legacy tests may target the full KnowledgeHub architecture; review and adapt them rather than assuming all legacy tests apply to Lite.

## Data and repository safety

- The documents and claim records are **synthetic**.
- Never commit `.env`, API keys, checkpoint SQLite files, `data/claim_status.sqlite`, `chroma_db/`, generated logs, or local virtual environments.
- A fresh clone requires its own environment variables and rebuilt Chroma index. SQLite tracking begins empty unless a database is separately restored.
- Keep any archived full-project modules outside this Lite repository.

## Known limitations and future work

- No authentication, backend RBAC, production audit/security controls, or claim settlement.
- `request_information` records a decision but does not yet provide evidence submission or automatic reassessment.
- One tracked assessment per claim is used for simple duplicate prevention; a deliberate reassessment/versioning flow is not yet implemented.
- Runtime persistence and recovery across interrupted database/graph operations need hardening for production use.
- A unified Knowledge Assistant that routes between RAG and tools is a possible future UI simplification, **not a current feature**.

## Project purpose

This Lite version is intentionally scoped for an individual mock-client interview: explainable RAG, deterministic tools, a small multi-agent graph, a single human-review checkpoint, and a practical Streamlit/FastAPI demo.
