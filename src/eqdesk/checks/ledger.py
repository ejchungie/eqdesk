"""Universal ledger checks and their enum registry."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

import pandas as pd

from eqdesk.checks.registry import CheckSpec
from eqdesk.checks.result import CheckResult

CASH_TOLERANCE = 0.01
SHARE_TOLERANCE = 1e-9


@dataclass
class PaperData:
    """Saved paper-account records used by ledger checks."""

    account: dict | None = None
    trades: pd.DataFrame = field(default_factory=pd.DataFrame)
    positions: pd.DataFrame = field(default_factory=pd.DataFrame)
    value: pd.DataFrame = field(default_factory=pd.DataFrame)
    holdings_history: pd.DataFrame = field(default_factory=pd.DataFrame)


def _filled(trades: pd.DataFrame) -> pd.DataFrame:
    return trades[trades["status"] == "filled"]


def ledger_cash(paper: PaperData) -> CheckResult:
    """Replaying fills from starting cash gives the saved cash."""
    fills = _filled(paper.trades)
    signed = fills["notional"].where(fills["side"] == "sell", -fills["notional"]) - fills["fee"]
    replayed = paper.account["start_cash"] + signed.sum()
    rows = pd.DataFrame([{"replayed": replayed, "saved": paper.account["cash"]}]) \
        if abs(replayed - paper.account["cash"]) > CASH_TOLERANCE else pd.DataFrame()
    return CheckResult.judge("ledger_cash", rows, f"cash replayed from {len(fills)} fills matches the account")


def ledger_shares(paper: PaperData) -> CheckResult:
    """Saved positions equal bought shares minus sold shares."""
    fills = _filled(paper.trades)
    replayed = fills["shares"].where(fills["side"] == "buy", -fills["shares"]).groupby(fills["ticker"]).sum()
    replayed = replayed[replayed.abs() > SHARE_TOLERANCE]
    saved = paper.positions.set_index("ticker")["shares"] if not paper.positions.empty else pd.Series(dtype=float)
    both = pd.concat([replayed.rename("replayed"), saved.rename("saved")], axis=1).fillna(0.0)
    broken = both[(both["replayed"] - both["saved"]).abs() > SHARE_TOLERANCE].reset_index(names="ticker")
    return CheckResult.judge("ledger_shares", broken, f"all {len(both)} positions match their trades")


def account_total(paper: PaperData) -> CheckResult:
    """Cash plus position value equals the saved account and value-history total."""
    position_value = (paper.positions["shares"] * paper.positions["last_price"]).sum() if not paper.positions.empty else 0.0
    rebuilt = paper.account["cash"] + position_value
    last_value = paper.value.sort_values("date")["total"].iloc[-1] if not paper.value.empty else None
    rows = []
    if abs(rebuilt - paper.account["total"]) > CASH_TOLERANCE:
        rows.append({"what": "account total", "rebuilt": rebuilt, "saved": paper.account["total"]})
    if last_value is None or abs(last_value - paper.account["total"]) > CASH_TOLERANCE:
        rows.append({"what": "last value-history day", "rebuilt": paper.account["total"], "saved": last_value})
    return CheckResult.judge("account_total", pd.DataFrame(rows), "cash + positions = account total = last day's value")


class LedgerCheck(Enum):
    """Checks that reconcile a saved ledger with fills and positions."""

    CASH = CheckSpec("ledger_cash", ledger_cash)
    SHARES = CheckSpec("ledger_shares", ledger_shares)
    ACCOUNT_TOTAL = CheckSpec("account_total", account_total)

    def run(self, *args: Any, **kwargs: Any):
        return self.value.run(*args, **kwargs)


__all__ = ["LedgerCheck", "PaperData", "account_total", "ledger_cash", "ledger_shares"]
