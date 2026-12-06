"""What one book check returns (eq #57): its name, pass / warn / fail, a plain message and the rows behind it."""
from dataclasses import dataclass, field
from enum import Enum

import pandas as pd

SAMPLE_ROWS = 20  # rows kept with a saved result, so a run stays small


class Status(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    ACCEPTED = "accepted"  # a warning Eric accepted, with a reason (data_definitions/accepted_checks.py)


@dataclass(frozen=True)
class CheckDocument:
    """Persistence-shaped representation of a check result."""

    name: str
    status: str
    message: str
    broken_rows: int
    sample: tuple[dict, ...] = ()
    note: str = ""

    @classmethod
    def from_result(cls, result: "CheckResult") -> "CheckDocument":
        sample = tuple(result.rows.head(SAMPLE_ROWS).astype(str).to_dict("records")) if not result.rows.empty else ()
        return cls(result.name, result.status.value, result.message, len(result.rows), sample, result.note)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "status": self.status,
            "message": self.message,
            "broken_rows": self.broken_rows,
            "sample": list(self.sample),
            "note": self.note,
        }


class CheckRenderer:
    """Presentation helpers kept outside the check result value object."""

    @staticmethod
    def line(result: "CheckResult") -> str:
        note = f" ({result.note})" if result.note else ""
        return f"{result.status.value.upper():8} {result.name}: {result.message}{note}"


@dataclass
class CheckResult:
    name: str
    status: Status
    message: str
    rows: pd.DataFrame = field(default_factory=pd.DataFrame)
    note: str = ""

    @classmethod
    def judge(cls, name: str, rows: pd.DataFrame, message: str, failing: Status = Status.FAIL) -> "CheckResult":
        """Pass when no rows break the rule; otherwise `failing`, with the count in the message."""
        if rows.empty:
            return cls(name, Status.PASS, message)
        return cls(name, failing, f"{message}: {len(rows)} broken", rows)

    def accept(self, reason: str, date: str) -> "CheckResult":
        """A warning Eric accepted. Failures are never accepted."""
        if self.status != Status.WARN:
            return self
        return CheckResult(self.name, Status.ACCEPTED, self.message, self.rows, f"accepted {date}: {reason}")

    def to_document(self) -> dict:
        return CheckDocument.from_result(self).to_dict()

    def line(self) -> str:
        return CheckRenderer.line(self)
