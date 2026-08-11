"""
Gradio web UI: a Single File Review tab and a Project Folder Scan tab.
Progress streams via generator functions + gr.Progress so long LLM runs
don't look hung in the browser.
"""
import json
import os

import gradio as gr

from graph import run_review
from utils.project_analyzer import analyze_local_folder

CATEGORY_CHOICES = ["All", "bug", "security", "style", "improvement"]

SEV_ICON = {"critical": "\U0001f534", "high": "\U0001f7e0", "medium": "\U0001f7e1", "low": "\U0001f535"}
CAT_ICON = {"bug": "\U0001f41b", "security": "\U0001f512", "style": "✨", "improvement": "\U0001f4a1"}

PROGRESS_STEPS = [
    "Detecting language...",
    "Checking syntax & chunking...",
    "Running bug detector...",
    "Running security agent...",
    "Running style agent...",
    "Running improvement agent...",
    "Aggregating & deduplicating...",
    "Refining findings...",
]


def _filter_findings(findings, category):
    if category == "All":
        return findings
    return [f for f in findings if f.get("category") == category]


def _findings_markdown(findings):
    if not findings:
        return "**No issues found for this filter.**"
    lines = []
    for f in findings:
        sev = SEV_ICON.get(f.get("severity", "low"), "⚪")
        cat = CAT_ICON.get(f.get("category", "bug"), "\U0001f4cc")
        loc = f"L{f['line']}" if f.get("line") else "—"
        lines.append(f"### {sev} {cat} `{loc}` — {f.get('message', '')}")
        lines.append(f"> {f.get('suggestion', '')}")
        if f.get("code_snippet"):
            lines.append(f"```\n{f['code_snippet']}\n```")
        lines.append("")
    return "\n".join(lines)


def _summary_markdown(report):
    s = report.get("summary", {})
    lines = [
        f"## Score: {s.get('score', 0)}/100",
        f"**Language:** {report.get('language', 'Unknown')}  |  **Total findings:** {s.get('total', 0)}",
        "",
        f"- {SEV_ICON['critical']} Critical: {s.get('critical', 0)}",
        f"- {SEV_ICON['high']} High: {s.get('high', 0)}",
        f"- {SEV_ICON['medium']} Medium: {s.get('medium', 0)}",
        f"- {SEV_ICON['low']} Low: {s.get('low', 0)}",
    ]
    if not report.get("syntax_valid", True):
        lines.append(f"\n⚠️ **Syntax error:** {report.get('syntax_error')}")
    if report.get("agent_errors"):
        lines.append("\n### ⚠️ Agent errors")
        for e in report["agent_errors"]:
            lines.append(f"- {e}")
    return "\n".join(lines)


def _inline_view(code, findings):
    by_line = {}
    for f in findings:
        if f.get("line"):
            by_line.setdefault(f["line"], []).append(f)

    out = []
    for i, line in enumerate((code or "").splitlines(), start=1):
        out.append(f"{i:>4} | {line}")
        for f in by_line.get(i, []):
            sev = SEV_ICON.get(f.get("severity", "low"), "⚪")
            out.append(f"     |   {sev} {f.get('message', '')} -> {f.get('suggestion', '')}")
    return "\n".join(out)


def _project_summary_markdown(report):
    s = report["summary"]
    lines = [
        f"## Project Score: {report['project_score']}/100",
        f"**Files analyzed:** {report['files_analyzed']}  |  **Total findings:** {s['total']}",
        "",
        f"- {SEV_ICON['critical']} Critical: {s['critical']}",
        f"- {SEV_ICON['high']} High: {s['high']}",
        f"- {SEV_ICON['medium']} Medium: {s['medium']}",
        f"- {SEV_ICON['low']} Low: {s['low']}",
        "",
        "**Languages:** " + (", ".join(f"{k} ({v})" for k, v in report["language_distribution"].items()) or "n/a"),
    ]
    return "\n".join(lines)


def _top_issues_markdown(report):
    findings = report.get("top_critical_findings", [])
    if not findings:
        return "No critical/high findings."
    lines = []
    for f in findings:
        sev = SEV_ICON.get(f.get("severity", "low"), "⚪")
        loc = f"{f.get('file', '?')}:L{f['line']}" if f.get("line") else f.get("file", "?")
        lines.append(f"- {sev} **{loc}** — {f.get('message', '')}")
    return "\n".join(lines)


with gr.Blocks(title="AI Code Review Assistant") as demo:
    gr.Markdown("# AI Code Review Assistant")
    gr.Markdown("Multi-agent LLM code review for bugs, security, style, and improvements.")

    with gr.Tabs():
        # ---------------------------------------------------------- Tab 1 --
        with gr.TabItem("Single File Review"):
            with gr.Row():
                with gr.Column(scale=2):
                    code_input = gr.Code(label="Code", lines=20)
                    filename_input = gr.Textbox(
                        label="Filename (optional, helps language detection)",
                        placeholder="example.py",
                    )
                    category_filter = gr.Dropdown(CATEGORY_CHOICES, value="All", label="Category filter")
                    review_btn = gr.Button("Review Code", variant="primary")
                with gr.Column(scale=3):
                    with gr.Tabs():
                        with gr.TabItem("Summary"):
                            summary_out = gr.Markdown()
                        with gr.TabItem("Findings"):
                            findings_out = gr.Markdown()
                        with gr.TabItem("Inline View"):
                            inline_out = gr.Code(label="Inline annotations", interactive=False)
                        with gr.TabItem("Raw JSON"):
                            json_out = gr.Code(label="Raw JSON", language="json", interactive=False)

            report_state = gr.State({})
            code_state = gr.State("")

            def _run_review(code, filename, category, progress=gr.Progress()):
                if not code or not code.strip():
                    yield gr.update(interactive=True), "Paste some code first.", "", "", "{}", {}, ""
                    return

                yield gr.update(interactive=False), "Running review...", "", "", "{}", {}, code
                for i, step in enumerate(PROGRESS_STEPS):
                    progress((i + 1) / (len(PROGRESS_STEPS) + 1), desc=step)

                report = run_review(code, filename=filename or None)
                progress(1.0, desc="Done")

                findings = _filter_findings(report.get("findings", []), category)
                yield (
                    gr.update(interactive=True),
                    _summary_markdown(report),
                    _findings_markdown(findings),
                    _inline_view(code, findings),
                    json.dumps(report, indent=2),
                    report,
                    code,
                )

            review_btn.click(
                _run_review,
                inputs=[code_input, filename_input, category_filter],
                outputs=[review_btn, summary_out, findings_out, inline_out, json_out, report_state, code_state],
            )

            def _refilter(report, code, category):
                findings = _filter_findings(report.get("findings", []), category)
                return _findings_markdown(findings), _inline_view(code, findings)

            category_filter.change(
                _refilter,
                inputs=[report_state, code_state, category_filter],
                outputs=[findings_out, inline_out],
            )

        # ---------------------------------------------------------- Tab 2 --
        with gr.TabItem("Project Folder Scan"):
            with gr.Tabs():
                with gr.TabItem("Upload Folder"):
                    folder_upload = gr.File(label="Upload project folder", file_count="directory")
                    scan_upload_btn = gr.Button("Scan Uploaded Folder", variant="primary")
                with gr.TabItem("Local Path"):
                    path_input = gr.Textbox(label="Absolute path to local repo", placeholder="/path/to/project")
                    scan_path_btn = gr.Button("Scan Path", variant="primary")

            scan_progress_out = gr.Markdown()
            with gr.Tabs():
                with gr.TabItem("Project Summary"):
                    project_summary_out = gr.Markdown()
                with gr.TabItem("File Breakdown"):
                    file_breakdown_out = gr.Dataframe(
                        headers=["File", "Language", "Score", "Findings"], interactive=False
                    )
                with gr.TabItem("Top Issues"):
                    top_issues_out = gr.Markdown()
                with gr.TabItem("Raw JSON"):
                    project_json_out = gr.Code(label="Raw JSON", language="json", interactive=False)

            def _run_scan(root, progress=gr.Progress()):
                if not root or not os.path.isdir(root):
                    yield "Enter a valid local directory path.", "", [], "", "{}"
                    return

                def cb(frac, msg):
                    progress(frac, desc=msg)

                report = analyze_local_folder(root, cb)
                yield (
                    f"Done — {report['files_analyzed']} files reviewed",
                    _project_summary_markdown(report),
                    [[r["filename"], r["language"], r["score"], r["findings_count"]] for r in report["per_file"]],
                    _top_issues_markdown(report),
                    json.dumps(report, indent=2),
                )

            scan_path_btn.click(
                _run_scan,
                inputs=[path_input],
                outputs=[scan_progress_out, project_summary_out, file_breakdown_out, top_issues_out, project_json_out],
            )

            def _run_scan_upload(files, progress=gr.Progress()):
                if not files:
                    yield "Upload a folder first.", "", [], "", "{}"
                    return
                common_root = os.path.commonpath([f.name for f in files])
                yield from _run_scan(common_root, progress)

            scan_upload_btn.click(
                _run_scan_upload,
                inputs=[folder_upload],
                outputs=[scan_progress_out, project_summary_out, file_breakdown_out, top_issues_out, project_json_out],
            )

demo.queue()

if __name__ == "__main__":
    demo.launch()
