from dataclasses import dataclass
from typing import Literal

Status = Literal["PASS", "FAIL", "SKIP", "ERROR"]


@dataclass
class Block:
    file: str
    line: int
    lang: str
    code: str
    expected: str | None = None
    tags: tuple[str, ...] = ()


@dataclass
class Result:
    block: Block
    status: Status
    stdout: str = ""
    stderr: str = ""
    duration: float = 0.0
    exit_code: int | None = None
    message: str = ""
    diff: str = ""
