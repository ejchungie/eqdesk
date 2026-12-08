# definitions

Small frozen dataclasses the rest of the desk passes around. They compare by value and can be dict keys.

| File | Class | Fields |
|---|---|---|
| `nation.py` | `Nation` | `full_name`, `short` (two letters) |
| `universe.py` | `Universe` | `nation`, `universe_size` (how many of the nation's stocks the strategy looks at) |
| `check.py` | `CheckStatus` | `PASS`, `WARN`, `FAIL`, `ACCEPTED` |
| `check.py` | `Check` | `name`, `status`, `message`; `to_dict()` / `Check.from_dict(...)` |

```python
from eqdesk.definitions.nation import Nation
from eqdesk.definitions.universe import Universe
from eqdesk.definitions.check import Check, CheckStatus

korea = Nation("SOUTH KOREA", "KR")
universe = Universe(korea, 40)

check = Check("weights", CheckStatus.PASS, "weights add up to 1")
saved = check.to_dict()          # {"name": "weights", "status": "pass", "message": "..."}
assert Check.from_dict(saved) == check
```

`to_dict` saves the status as its plain value (`"pass"`), so a saved check reads back with `from_dict`.
