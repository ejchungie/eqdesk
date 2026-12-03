"""BaseProvider: one named MongoDB database; the other providers only choose the name."""
from eqdesk.database.mongodb import MongoDb


class BaseProvider:
    """One MongoDB database, by name (eq #34). Callers use .database; subclasses only pick the name."""

    def __init__(self, name: str):
        self.name = name
        self.database = MongoDb(name)
