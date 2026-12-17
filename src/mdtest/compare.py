import difflib
import re


def normalize(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.replace("\r\n", "\n").splitlines()).strip("\n")


def compare(
    expected: str, actual: str, ignore_patterns: list[str] | None = None
) -> tuple[bool, str]:
    left, right = normalize(expected), normalize(actual)
    for pattern in ignore_patterns or []:
        left = re.sub(pattern, "<IGNORED>", left)
        right = re.sub(pattern, "<IGNORED>", right)
    expression = ""
    parts = re.split(r"(<ANY>)", left)
    for part in parts:
        expression += r"[^\n]*?" if part == "<ANY>" else re.escape(part)
    ok = re.fullmatch(expression, right, flags=re.DOTALL) is not None
    diff = (
        ""
        if ok
        else "\n".join(
            difflib.unified_diff(
                left.splitlines(),
                right.splitlines(),
                fromfile="expected",
                tofile="actual",
                lineterm="",
            )
        )
    )
    return ok, diff
