"""Check results: a check's name, its status and a one-line message, and how they are saved."""
from dataclasses import dataclass
from enum import Enum

import pandas as pd

class CheckStatus(str, Enum):
    """How a check came out. Only FAIL should stop a run."""

    PASS = "pass"          # no rows break the rule
    WARN = "warn"          # rows break the rule, but the problem may be acceptable
    FAIL = "fail"          # rows break the rule and the data is wrong
    ACCEPTED = "accepted"  # a warning that was reviewed and accepted, with a reason

@dataclass(frozen=True)
class Check:
    """One check result, in the shape it is saved: `to_dict` writes it, `from_dict` reads it back.

    The status is saved as its plain value ("pass", "warn", ...), not the enum's repr."""

    name: str
    status: "CheckStatus"
    message: str

    @classmethod
    def from_dict(cls, document_dict: dict) -> "Check":
        """Rebuild a document from `to_dict` output (e.g. a saved check run)."""
        return cls(
            name=document_dict["name"],
            status=CheckStatus(document_dict["status"]),
            message=document_dict["message"],
        )

    def to_dict(self) -> dict:
        """The result as a plain dict, ready to store: name, status (its value) and message."""
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message,
        }
