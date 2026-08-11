# AI Code Review Assistant — Build Notes

**Original build date:** 2026-06-25

> These are historical design notes from the original prototyping session.
> See [README.md](README.md) for the current, authoritative usage docs. A few
> things have since changed from what's described below:
> - `llm_client.py` no longer hardcodes an internal endpoint as the default;
>   it defaults to the public OpenAI API and takes any OpenAI-compatible
>   endpoint via `LITELLM_BASE_URL`.
> - SSL verification is on by default; skipping it requires explicitly
>   setting `LITELLM_INSECURE_SKIP_VERIFY=true`, rather than being hardcoded
>   off.
> - `agents/common.py` was added to share LLM-call/JSON-parsing/error-tracking
>   logic across the four agents instead of duplicating it in each file.

---

## Problem statement

Software development teams spend significant time performing manual code
reviews to identify bugs, security issues, and style inconsistencies.
Automated static analysis tools produce many false positives and lack
contextual understanding. The goal was to build an AI assistant that accepts
code snippets, analyzes them using an LLM, and returns structured review
comments.

---

## Architecture

### LangGraph pipeline

```
preprocessor → analysis → aggregator → refiner →(conditional)→ formatter → END
```

- **preprocessor** — language detection, syntax check, chunking (80 lines with
  10-line overlap)
- **analysis** — calls all 4 specialist agents sequentially
- **aggregator** — deduplicates findings by line + category, sorts by severity
- **refiner** — self-critique LLM pass to filter false positives (max 2 rounds)
- **formatter** — builds final report with score, findings, per-category
  grouping

### Four specialist agents

| Agent | Focus |
|---|---|
| Bug Detector | Null refs, off-by-one, resource leaks, logic errors, exception handling |
| Security Agent | OWASP Top-10, SQL injection, hardcoded secrets, XSS, insecure deserialization |
| Style Agent | Language conventions, bare except, mutable defaults, naming |
| Improvement Agent | Idiomatic rewrites, performance, modern language features |

Each agent:
- Has a language-aware system prompt (adapts checks to Python vs Go vs Java etc.)
- Enforces JSON output
- Tracks errors in the `agent_errors` state key (no silent failures)
- Adjusts line numbers correctly for chunked code

---

## Bugs fixed during the original build

### 1. `gr.Code` placeholder argument (Gradio 5.x)
**Error:** `TypeError: Code.__init__() got an unexpected keyword argument 'placeholder'`
**Fix:** Don't pass `placeholder=` to `gr.Code`.

### 2. LangGraph parallel fan-out incompatibility
**Error:** `InvalidUpdateError: At key 'result': Can receive only one value per step`
**Root cause:** LangGraph requires an `Annotated` reducer on every state key
written by parallel branches. The original design used `Send()` fan-out to 4
agents in parallel.
**Fix:** Replaced `Send()` fan-out with a single `analysis_node` that calls
all 4 agents sequentially. Graph shape simplified to a linear pipeline.

### 3. Silent agent failures → false 100/100 score
**Error:** All agents returned `[]` silently when the LLM call failed; the
formatter scored 0 findings as 100/100.
**Fix:**
- Each agent appends errors to `agent_errors: List[str]` in state
- `analysis_node` merges all agent errors
- `formatter_node` returns `score=0` when `agent_errors` is present and there
  are zero findings
- The UI/CLI surface the exact error messages instead of a false clean score

### 4. SSL certificate verification failure against a self-signed lab endpoint
**Root cause:** `httpx` enforces SSL by default, and the original lab
endpoint used an internal certificate not in the system trust store.
**Fix:** Made SSL verification configurable via `LITELLM_INSECURE_SKIP_VERIFY`
rather than disabling it unconditionally — see the note at the top of this
file.

### 5. langchain-openai parameter rename
**Root cause:** `langchain-openai` renamed `openai_api_base` → `base_url` and
`openai_api_key` → `api_key`.
**Fix:** Updated `llm_client.py` to the current parameter names.

### 6. Bare `except:` not detected
**Symptom:** 6/7 planted issues found; bare `except:` was missed.
**Fix:** Added an explicit instruction to the style agent's prompt calling
out bare/broad exception handling.

---

## Validation results (original session, against a live LLM endpoint)

### Single file (planted-bug Python code)
7/7 planted issues detected: shell injection, path traversal, syntax error,
insecure deserialization (`pickle.load`), bare `except:`, unclosed file
handles, mutable default argument.

### Project scan (7 synthetic files, one per language)
Overall project score: 28/100, 71 total findings (12 critical, 39 high,
17 medium) across Python, Shell, Go, Rust, JavaScript, TypeScript, and Java
examples.

*(These numbers are from a specific LLM/prompt combination at the time and
will vary by model — re-run `validate_planted_bugs.py` /
`validate_project_scan.py` against your own endpoint to reproduce.)*
