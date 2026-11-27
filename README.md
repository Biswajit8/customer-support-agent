# AI Customer Support Resolution & Escalation System

An agentic, LLM-based customer support system for a fictional online store (ShopEase). It answers policy questions from a knowledge base using Retrieval-Augmented Generation (RAG), checks order status, keeps multi-turn conversation history, and escalates to a human by creating a ticket when it cannot safely resolve a query.

> **Guiding principle:** a support system should know when to answer, when to retrieve information, and when to admit that it doesn't know.

All data is synthetic: the ShopEase policies, mock orders and test questions were written for this project. No real company or customer data is used.

## Features

- **Grounded answers (RAG):** policy questions are answered only from retrieved policy text, with the source files returned alongside the answer.
- **Agentic workflow (LangGraph):** a planner classifies each message and routes it to the right node.
- **Escalation with tickets:** disputes, human requests, delayed orders, out-of-scope questions and cases the policies don't cover create a ticket in SQLite and tell the customer the ticket number.
- **Multi-turn conversations:** history is stored per `session_id`, so a bare "ORD1001" after "Where is my order?" is understood.
- **Order status lookup:** mock order data, including a delayed order that triggers escalation.
- **Streamlit UI:** a chat interface with an agent-style view of open tickets.
- **Tests and evaluation:** an offline Pytest suite, real-LLM scenario tests and a measured evaluation, including a comparison against a plain LLM without retrieval.

## Architecture

```
Streamlit UI  ->  FastAPI (/chat, /tickets)  ->  LangGraph workflow  ->  Groq (gpt-oss-20b)
                        |                              |
                     SQLite                     FAISS + fastembed
            (messages, tickets)               (policy knowledge base)
```

### Agent workflow

```mermaid
flowchart TD
    START([Customer message]) --> P[Planner]
    P -->|policy_question| K[Knowledge: FAISS retrieval]
    P -->|order_status| O[Order status: mock lookup]
    P -->|human_request, dispute, out_of_scope| E[Escalation: create ticket]
    K -->|relevant policy found| R[Resolution: grounded answer]
    K -->|nothing relevant| E
    R -->|answered| END([Response])
    R -->|policy does not cover it| E
    O -->|status found or order ID requested| END
    O -->|delayed order| E
    E --> END
```

| Node         | Responsibility                                                                                                                                                                                                                                                        |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Planner      | Classifies the latest message (using recent history) into `policy_question`, `order_status`, `human_request`, `dispute` or `out_of_scope`. An unparseable label falls back to `policy_question`, which still passes through retrieval and the grounded-answer checks. |
| Knowledge    | Retrieves policy chunks from FAISS and drops anything below the relevance threshold.                                                                                                                                                                                  |
| Resolution   | Generates an answer from the retrieved context only, or signals that the policy does not cover the question.                                                                                                                                                          |
| Order status | Looks up an order ID found in the message or earlier in the session.                                                                                                                                                                                                  |
| Escalation   | Creates a ticket with a reason and returns a customer message containing the ticket number.                                                                                                                                                                           |

## Tech stack

| Component     | Technology                                                            |
| ------------- | --------------------------------------------------------------------- |
| Language      | Python 3.11+                                                          |
| API           | FastAPI, Pydantic, Uvicorn                                            |
| LLM           | Groq API, `openai/gpt-oss-20b`                                        |
| Orchestration | LangGraph                                                             |
| RAG           | LangChain text splitters, fastembed (`BAAI/bge-small-en-v1.5`), FAISS |
| Database      | SQLite (standard library `sqlite3`)                                   |
| UI            | Streamlit                                                             |
| Testing       | Pytest, httpx                                                         |

Groq has no embeddings API, so embeddings run locally with a small ONNX model. This keeps the project free to run and light enough for a modest laptop.

## Project structure

```
customer-support-agent/
├── app/
│   ├── main.py              FastAPI app: /chat and /tickets
│   ├── llm.py               Shared Groq call helper
│   ├── db.py                SQLite: messages and tickets
│   ├── agents/
│   │   ├── state.py         Shared graph state
│   │   ├── nodes.py         Planner, knowledge, resolution, order status, escalation
│   │   └── graph.py         LangGraph wiring and routing
│   ├── data/orders.py       Mock order data
│   └── rag/
│       ├── ingest.py        Load and chunk policy documents
│       ├── vectorstore.py   Embeddings and FAISS index
│       └── retriever.py     Retrieval with relevance threshold
├── knowledge_base/          Five synthetic ShopEase policy files
├── tests/                   Pytest suite
├── streamlit_app.py         Chat UI
├── run_eval.py              Evaluation script (writes evaluation_results.md)
├── eval_repeat.py           Repeated-run escalation check against the live API
├── test_retrieval.py        Prints retrieval scores for sample queries
├── test_multiturn.py        Multi-turn conversation demo against the live API
├── pytest.ini
├── requirements.txt
└── README.md
```

## Setup

Requires Python 3.11 or newer. The commands below are for Windows PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.

Create a `.env` file in the project root (get a free key from https://console.groq.com/):

```
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=openai/gpt-oss-20b
```

Never commit `.env`. It is listed in `.gitignore`.

The first run downloads the embedding model (about 70 MB) and builds the FAISS index into `faiss_index/`. Later runs reuse it. If you change a file in `knowledge_base/`, delete `faiss_index/` so the index is rebuilt.

## Run

Use two terminals, both with the virtual environment active.

```powershell
# Terminal 1: backend
uvicorn app.main:app --reload

# Terminal 2: UI
streamlit run streamlit_app.py
```

- UI: http://localhost:8501
- API docs (Swagger): http://127.0.0.1:8000/docs
- Open tickets: http://127.0.0.1:8000/tickets?status=open

Example request:

```json
POST /chat
{ "message": "Can I return a product after 15 days?", "session_id": "optional-session-id" }
```

The response includes `response`, `sources`, `escalate`, `intent`, `reason`, `ticket_id` and `session_id`. Omit `session_id` to start a new conversation, and reuse the returned one to continue it.

## Testing

```powershell
pytest -v            # 43 offline tests, no API calls, a few seconds
pytest -m llm -v     # 10 scenario tests against the real Groq API
```

- **Offline tests** replace the LLM with a deterministic fake, so they test this project's own logic: routing, ticket creation, order ID extraction, session isolation, retrieval and the HTTP API. Each test uses a throwaway database.
- **LLM tests** check both the planner's intent and the escalation decision for real model output. They need network access and a Groq key.

## Evaluation

`python run_eval.py` runs 22 questions (14 policy questions, 2 order lookups, 6 that should escalate), each twice through the full graph, and writes `evaluation_results.md`.

| Metric                                            | Result       |
| ------------------------------------------------- | ------------ |
| Retrieval top-1 hit rate                          | 14/14 (100%) |
| Retrieval hit rate (any retrieved chunk)          | 14/14 (100%) |
| Planner intent accuracy                           | 44/44 (100%) |
| Answer / escalate decision accuracy               | 44/44 (100%) |
| Policy fact accuracy, with RAG                    | 28/28 (100%) |
| Policy fact accuracy, plain LLM without retrieval | 11/28 (39%)  |

**How to read this.** Fact accuracy checks that an answer contains the specific facts stated in the policy (for example "10 days" or "48 hours"). The plain-LLM baseline receives only a minimal prompt and no policy text. Its 39% comes mostly from generic terms it can guess, while it cannot state the policy-specific rules.

**An evaluation bug worth noting.** The first run reported 93% fact accuracy for RAG. Inspecting the failing answer showed the model had written "48 hours" with a narrow no-break space (U+202F), which defeated exact string matching. The answer itself was correct. The checker now normalises Unicode before comparing, and the baseline figure rose from 21% to 39% for the same reason.

## Design decisions

- **Chunking was inspected and fixed.** The first splitter produced title-only chunks and cut rules mid-sentence. Titles are now treated as metadata, splitting happens at line boundaries, and the policy title is prepended to every chunk. A regression test guards this.
- **Relevance threshold from measured scores.** Retrieval scores for answerable questions were 0.63 or higher and for unrelated ones 0.46 or lower, so the cutoff is 0.55. A second relative cutoff (within 0.10 of the best score) keeps the returned `sources` list tight.
- **Escalation is a routing decision, not only a prompt rule.** Early on, a question about a wrong refund amount escalated in one run and was answered, with invented details, in the next. Similarity scores measure topic, not whether a policy answers the question. So disputes and human requests are now routed to escalation by the planner, and the prompt rule remains as a second safety net.
- **Fail-safe defaults.** An unparseable planner label falls back to the grounded-answer path. An empty or `[ESCALATE]` model answer escalates. No relevant retrieval means the LLM is never called.
- **Deterministic and nondeterministic testing are separated.** Offline tests check logic reliably. LLM tests measure model behaviour and are run on demand.
- **Sessions are isolated by `session_id`.** History is loaded per session only, and tests check that nothing leaks across sessions.

## Limitations

- The policies, mock orders and questions are all synthetic and written by the same author, so the evaluation is a friendly test set. It shows the pipeline works, not how it copes with messy real traffic.
- Fact accuracy uses keyword matching, which confirms key facts are present but not that the whole answer is faithful. Sample size is small (22 questions).
- Order lookup uses a small in-memory mock. Within a session, the most recent order ID mentioned is reused.
- Out-of-scope questions currently create a ticket for a human. A production system would more likely decline politely without consuming agent time.
- Tickets are created and listed but there is no agent workflow for resolving them, and there is no authentication.
- SQLite and a single process are fine for a demo, not for concurrent production use.
- `langchain-community` is being sunset upstream. The embedding wrapper should migrate to a standalone integration package.
- Groq's free tier has rate limits, which is why the evaluation script pauses between calls.

## Possible next steps

- Larger, independently written evaluation set, plus faithfulness scoring (for example with RAGAS or a judge model).
- Decline-politely path for out-of-scope questions.
- Agent-side ticket resolution and status updates.
- Real order system integration and customer authentication.
- Hybrid retrieval (keyword plus vector) and re-ranking for larger knowledge bases.
