# database

`MongoDb` (`mongodb.py`) implements `DatabaseInterface` over pymongo. It is the only code in eqdesk that talks to
MongoDB.

```python
from eqdesk.database.mongodb import MongoDb

db = MongoDb("KR_prices")                      # localhost:27017, 2-second timeout
# db = MongoDb("KR_prices", uri="mongodb+srv://...", live=True)   # a hosted server by URI
db.connect()                                   # raises if the server doesn't answer
db.insert_many("prices", [{"date": "2026-12-08", "ticker": "005930", "price": 71000}])
latest = db.last_document("prices", "date", {"ticker": "005930"})
db.close()
```

| Behaviour | Detail |
|---|---|
| Connecting | nothing connects until `connect()`; it checks the server and re-raises the timeout if it is down |
| Reads | `find_one`, `find_many` and `last_document` return plain dicts without `_id` |
| Ids | `insert_one` / `insert_many` return ids as text; an empty `insert_many` writes nothing |
| Upsert | `upsert_by_field` matches on one field of the document and sets the rest |
| Indexes | `create_index` gives every field the same direction; several fields make one compound index |
| Drops | `drop_collection` and `clear_database` return False instead of raising on error |

Importing the module calls `logging.basicConfig(level=INFO)`.
