# Automated PR Code Review & Refactoring Agent

A serverless, multi-agent Python code review and refactoring pipeline built with **LangGraph**, **Pydantic**, and deterministic **AST security guardrails**, running automatically on Pull Requests via **GitHub Actions**.

---

## Architecture Overview

Unlike naive LLM wrappers that blindly trust generated code, this system enforces a **Generate → Verify (Deterministic) → Evaluate (Semantic) → Self-Correct** loop per file before posting unified diffs to a Pull Request.

```text
GitHub Pull Request (opened / synchronize / reopened)
        │
        ▼
  GitHubPRClient (httpx) ──► Fetches modified .py files
        │
        ▼
  PRBatchRunner (Generator / Yield) ──► Isolated per-file execution
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│                  LangGraph State Machine                  │
│                                                           │
│   ┌──────────────┐      ┌──────────────────────────────┐  │
│   │ Worker Agent │─────►│ Deterministic AST Guardrails │  │
│   │ (Structured  │      │ • Syntax validation (ast)    │  │
│   │  Outputs)    │      │ • Forbidden imports/calls    │  │
│   └──────────────┘      └──────────────┬───────────────┘  │
│          ▲                             │                  │
│          │              ┌──────────────┴───────────────┐  │
│          │ (Retry +     │ Pass                         │ Fail
│          │  Feedback)   ▼                              ▼  │
│          │      ┌───────────────┐              [Append Error &
│          └──────│Evaluator Agent│               Retry <= Max]
│                 └───────┬───────┘                         │
│                         │ APPROVED                        │
└─────────────────────────┼─────────────────────────────────┘
                          │
                          ▼
        Markdown Report + Unified Diff (difflib)
                          │
                          ▼
        Posted automatically as a PR Comment
```

---

## Key Engineering Highlights

* **Deterministic AST Guardrails (`src/guardrails.py`):** Uses Python's built-in `ast` module to statically validate syntax and block dangerous imports (`os`, `subprocess`, `sys`, `shutil`) and dynamic execution calls (`eval`, `exec`, `__import__`) before semantic evaluation—saving LLM tokens and preventing unsafe suggestions.
* **Self-Correction Loop (`src/orchestrator.py`):** Built on `LangGraph` `StateGraph`. If refactored code fails AST checks or receives a `FAIL` status from the Evaluator, actionable feedback is appended to `feedback_history` and routed back to the Worker Agent up to a bounded retry limit.
* **Structured Outputs (`src/schemas.py`):** Enforces strict schema contracts (`WorkerOutput`, `EvaluatorOutput`, `FileReviewResult`) using Pydantic v2 and OpenAI-compatible structured parsing.
* **Resilient Batch Processing (`src/pr_runner.py`):** Streams multi-file PR reviews via Python generators (`yield`) with per-file exception isolation so a single malformed file never crashes the entire PR pipeline.
* **Serverless CI/CD (`.github/workflows/pr_agent.yml`):** Executes cleanly inside ephemeral GitHub Actions runners using `GITHUB_TOKEN` with least-privilege permissions (`pull-requests: write`).

---

## Project Structure

```text
├── .github/workflows/
│   └── pr_agent.yml        # GitHub Actions workflow triggered on PR events
├── src/
│   ├── agents.py           # Worker & Evaluator LLM agents (structured outputs)
│   ├── config.py           # Cached pydantic-settings configuration
│   ├── github_client.py    # httpx client for GitHub REST API
│   ├── guardrails.py       # Deterministic AST syntax & security analyzer
│   ├── orchestrator.py     # LangGraph state machine & conditional routing
│   ├── pr_runner.py        # Batch file processor & unified diff report builder
│   └── schemas.py          # Pydantic state & validation models
├── tests/                  # Pytest unit & integration test suite
├── main.py                 # CI/CD entrypoint
└── pyproject.toml          # Dependencies & package metadata
```

---

## Setup & Usage

### 1. Configure Repository Secrets
In your GitHub repository, navigate to **Settings → Secrets and variables → Actions** and add:

| Secret Name | Description |
| :--- | :--- |
| `API_KEY` | API key for your OpenAI-compatible LLM provider |
| `BASE_URL` | Endpoint URL for the model provider |
| `CHAT_MODEL` | Model identifier (e.g., `qwen-plus`, `gpt-4o-mini`) |

*(Note: `GITHUB_TOKEN` is automatically provisioned by GitHub Actions.)*

### 2. Run Local Tests
```bash
pip install -e ".[dev]"
pytest
```

### 3. Trigger on Pull Requests
Open a Pull Request modifying any `.py` file against `main`. The workflow automatically reviews the changes, runs the self-correction loop if needed, and posts a Markdown report with unified diffs directly on the PR.