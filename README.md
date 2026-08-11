# AI Code Review Assistant

A multi-agent LLM code reviewer built on LangGraph. Paste in a file, point it at
a GitHub URL, or scan an entire local project, and four specialist agents —
bug, security, style, and improvement — review the code in parallel focus areas
and return a scored, structured report.

## Screenshots

*(Populated with illustrative sample findings for preview purposes — your own
results will reflect your configured LLM.)*

| | |
|---|---|
| ![Single File Review](docs/screenshots/single-file-summary.png) | ![Findings detail](docs/screenshots/single-file-findings.png) |
| ![Inline annotations](docs/screenshots/single-file-inline.png) | ![Project Folder Scan](docs/screenshots/project-folder-scan.png) |

## How it works

```
preprocessor → analysis → aggregator → refiner →(conditional)→ formatter → END
```

- **preprocessor** — detects language/framework, checks syntax, and splits the
  file into overlapping chunks (80 lines, 10-line overlap) so large files fit
  in each agent's context window.
- **analysis** — runs all four specialist agents. Each one makes its own LLM
  call per chunk with a focused system prompt and adjusts line numbers back to
  the original file. LLM failures are tracked per-agent instead of swallowed,
  so a broken endpoint shows up as an explicit error rather than a false
  "0 issues found".
- **aggregator** — deduplicates findings that land on the same line/category
  and sorts everything by severity.
- **refiner** — a self-critique LLM pass that filters out false positives.
  Bounded to two rounds: it only loops back for a second pass if the first one
  removed a large share of findings.
- **formatter** — builds the final report: a 0–100 score, per-severity counts,
  and the flat findings list.

| Agent | Focus |
|---|---|
| Bug Detector | Null/undefined derefs, off-by-one errors, resource leaks, race conditions, logic errors |
| Security Agent | OWASP Top-10: injection, path traversal, insecure deserialization, hardcoded secrets, weak crypto |
| Style Agent | Language conventions, bare/broad exception handling, mutable default arguments, naming |
| Improvement Agent | Idiomatic rewrites, performance, simplification |

## Tech stack

| Component | Library |
|---|---|
| LLM orchestration | LangGraph |
| LLM chains | LangChain + langchain-openai |
| LLM backend | Any OpenAI-compatible endpoint (OpenAI, Azure OpenAI, a self-hosted LiteLLM proxy, etc.) |
| UI | Gradio |
| Language detection | Custom heuristics — filename extension → shebang → keyword patterns, zero dependencies |

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration

```bash
cp .env.example .env
```

Then edit `.env`:

```env
LITELLM_API_KEY=your-api-key-here
LITELLM_BASE_URL=https://api.openai.com/v1   # or your Azure/LiteLLM/internal endpoint
MODEL_NAME=gpt-4o
GITHUB_TOKEN=                                 # optional, for reviewing private/rate-limited GitHub repos
LITELLM_INSECURE_SKIP_VERIFY=false            # only "true" if your endpoint sits behind a private CA
```

**Never commit `.env`.** It's already excluded via `.gitignore` — if you fork
this repo, double-check your key never ends up in a commit.

## Usage

```bash
# Review a single local file
python main.py review path/to/file.py

# Review a file straight from GitHub
python main.py review https://github.com/owner/repo/blob/main/app.py

# Scan every recognized source file in a local repo
python main.py scan ./my-project

# Get JSON instead of the formatted text report
python main.py review path/to/file.py --format json

# Launch the Gradio web UI (Single File Review + Project Folder Scan tabs)
python main.py ui
# → http://localhost:7860
```

## Testing

```bash
# Offline unit tests — no LLM calls, no credentials needed
python smoke_test.py

# End-to-end validation against a planted-bug Python file (needs LLM credentials)
python validate_planted_bugs.py

# End-to-end validation across data/synthetic_examples (needs LLM credentials)
python validate_project_scan.py
```

## Language support

30+ languages via filename extension, shebang, and keyword heuristics:
Python, JavaScript, TypeScript, Java, Go, Rust, C, C++, C#, Kotlin, Scala,
Swift, Dart, Ruby, PHP, Perl, Shell/Bash, PowerShell, SQL, R, Lua, Julia,
MATLAB, Haskell, Elixir, Erlang, Clojure, F#, HTML, CSS, SCSS, XML, JSON,
YAML, TOML, Terraform.

## Project structure

```
code-reviewer/
├── main.py                     CLI: review / scan / ui commands
├── graph.py                    LangGraph assembly + run_review()
├── state.py                    ReviewState TypedDict
├── llm_client.py                ChatOpenAI factory for any OpenAI-compatible endpoint
├── language_detector.py        Language/framework detection
├── smoke_test.py                Offline unit tests
├── validate_planted_bugs.py     End-to-end validation (single file)
├── validate_project_scan.py     End-to-end validation (project scan)
├── agents/
│   ├── common.py                Shared LLM-call/JSON-parse/error-tracking plumbing
│   ├── bug_detector.py
│   ├── security_agent.py
│   ├── style_agent.py
│   └── improvement_agent.py
├── nodes/
│   ├── preprocessor.py
│   ├── aggregator.py
│   ├── refiner.py
│   └── formatter.py
├── ui/
│   └── gradio_app.py            Two-tab UI: Single File Review + Project Folder Scan
├── utils/
│   ├── repo_scanner.py          Local directory walker
│   ├── github_loader.py         GitHub URL loader
│   └── project_analyzer.py     Multi-file orchestration + project report
└── data/
    └── synthetic_examples/      One deliberately-buggy file per supported language, for testing
```

## Notes

- `LITELLM_INSECURE_SKIP_VERIFY` defaults to secure (SSL verification on).
  Only set it to `true` if you're pointed at an internal endpoint behind a
  private CA — never for a public endpoint, since disabling verification
  exposes your API key to interception.
- Agent and refiner LLM failures are surfaced in `agent_errors` in the report
  rather than silently producing an empty, falsely-clean result.
