import json
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from rich.console import Console
from rich.text import Text

from mdtest.models import Result


def report(
    results: list[Result], fmt: str = "text", output: str | None = None, color: bool = True
) -> str:
    if fmt == "json":
        counts = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "SKIP", "ERROR")}
        content = json.dumps(
            {
                "version": "0.1.0",
                "summary": {"total": len(results), **{k.lower(): v for k, v in counts.items()}},
                "results": [
                    {
                        "file": r.block.file,
                        "line": r.block.line,
                        "lang": r.block.lang,
                        "status": r.status,
                        "duration": r.duration,
                        "exit_code": r.exit_code,
                        "expected": r.block.expected,
                        "stdout": r.stdout,
                        "stderr": r.stderr,
                        "message": r.message,
                    }
                    for r in results
                ],
            },
            indent=2,
        )
    elif fmt == "junit":
        root = Element("testsuites")
        for filename in sorted({r.block.file for r in results}):
            subset = [r for r in results if r.block.file == filename]
            suite = SubElement(
                root,
                "testsuite",
                name=filename,
                tests=str(len(subset)),
                failures=str(sum(r.status in {"FAIL", "ERROR"} for r in subset)),
                skipped=str(sum(r.status == "SKIP" for r in subset)),
            )
            for r in subset:
                case = SubElement(
                    suite,
                    "testcase",
                    name=f"line {r.block.line} {r.block.lang}",
                    time=str(r.duration),
                )
                if r.status == "SKIP":
                    SubElement(case, "skipped")
                elif r.status in {"FAIL", "ERROR"}:
                    SubElement(case, "failure", message=r.message or r.status).text = (
                        r.diff or r.stderr
                    )
        content = tostring(root, encoding="unicode")
    else:
        lines = []
        for r in results:
            lines.append(
                f"{r.block.file}:{r.block.line}  {r.block.lang}  {r.status}  ({r.duration:.1f}s)"
            )
            if r.message:
                lines.append(f"  {r.message}")
            if r.diff:
                lines.append(f"  {r.diff}")
            if r.stderr:
                lines.append(f"  stderr: {r.stderr.rstrip()}")
        counts = {s: sum(r.status == s for r in results) for s in ("PASS", "FAIL", "SKIP", "ERROR")}
        lines.append(
            f"{len(results)} blocks, {counts['PASS']} passed, {counts['FAIL']} failed, {counts['SKIP']} skipped, {counts['ERROR']} errors"
        )
        content = "\n".join(lines)
    if output:
        Path(output).write_text(content + ("\n" if fmt == "text" else ""), encoding="utf-8")
    elif fmt in {"json", "junit"}:
        import click

        click.echo(content)
    else:
        Console(force_terminal=color, no_color=not color).print(Text(content, no_wrap=False))
    return content
