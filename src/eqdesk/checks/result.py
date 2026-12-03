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
        sample = self.rows.head(SAMPLE_ROWS).astype(str).to_dict("records") if not self.rows.empty else []
        return {"name": self.name, "status": self.status.value, "message": self.message,
                "broken_rows": len(self.rows), "sample": sample, "note": self.note}

    def line(self) -> str:
        note = f" ({self.note})" if self.note else ""
        return f"{self.status.value.upper():8} {self.name}: {self.message}{note}"
