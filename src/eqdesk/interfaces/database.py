"""DatabaseInterface: the contract for one named database (connect, insert, find, index, delete, drop)."""
from abc import ABC, abstractmethod
from typing import Any


class DatabaseInterface(ABC):
    """One database by name. Subclasses implement the storage calls; `name` comes from the constructor.

    Collections are addressed by name, documents are plain dicts. `MongoDb` is the implementation."""

    def __init__(self,name:str):
        self._name = name

    @property
    def name(self) -> str:
        """The database's name, as given to the constructor."""
        return self._name

    @abstractmethod
    def connect(self) -> None:
        """Establish a database connection."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Close the database connection."""
        ...

    @abstractmethod
    def insert_one(self, collection_name: str, document: dict) -> str:
        """Insert one document; returns its id as text."""
        ...

    @abstractmethod
    def insert_many(self, collection_name: str, documents: list[dict]) -> list[str]:
        """Insert several documents; returns their ids as text. An empty list inserts nothing."""
        ...

    @abstractmethod
    def upsert_by_field(
        self,
        collection_name: str,
        query_field: str,
        document: dict[str, Any],
    ) -> bool:
        """Update the document whose `query_field` matches the one in `document`, or insert it if none does.
        Returns whether the write was acknowledged."""
        ...

    @abstractmethod
    def find_unique_values(
        self,
        collection_name: str,
        field_name: str,
        query: dict | None = None,
    ) -> list[Any]:
        """The distinct values of one field, optionally only among documents matching `query`."""
        ...

    @abstractmethod
    def find_one(
        self,
        collection_name: str,
        query: dict[str, Any],
    ) -> dict[str, Any] | None:
        """The first document matching `query`, or None."""
        ...

    @abstractmethod
    def find_many(
        self,
        collection_name: str,
        query: dict[str, Any] | None = None,
        limit: int = 0,
    ) -> list[dict[str, Any]]:
        """The documents matching `query` (all when None). `limit` 0 means no limit."""
        ...

    @abstractmethod
    def last_document(
        self,
        collection_name: str,
        sort_field: str,
        query: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """The matching document with the highest `sort_field` value (e.g. the latest date), or None."""
        ...

    @abstractmethod
    def create_index(
        self,
        collection_name: str,
        fields: list[str],
        *,
        unique: bool = False,
        name: str | None = None,
        descending: bool = False,
    ) -> str:
        """Index `fields` (several fields make one compound index), all in one direction. Returns the index name."""
        ...

    @abstractmethod
    def delete_many(
        self,
        collection_name: str,
        query: dict,
    ) -> int:
        """Delete the documents matching `query`; returns how many were deleted."""
        ...

    @abstractmethod
    def drop_collection(self, collection_name: str) -> bool:
        """Delete a whole collection and its indexes; returns whether it succeeded."""
        ...

    @abstractmethod
    def clear_database(self) -> bool:
        """Delete the whole database; returns whether it succeeded."""
        ...
