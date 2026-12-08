"""MongoDb: a thin wrapper over one MongoDB database (connect, find, insert, upsert, index, drop).

Default host localhost:27017. Reads return plain dicts without `_id`."""
import logging
from typing import Any, Dict, List, Optional
from pymongo import MongoClient, errors
from pymongo.collection import Collection
from pymongo import ASCENDING, DESCENDING
from eqdesk.interfaces.database import DatabaseInterface
# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("LocalMongoManager")


## TODO gotta hide most of these fields
class MongoDb(DatabaseInterface):
    """One database by name. Call connect() before use and close() after (Book does both as a context manager)."""

    def __init__(self, name: str, host: str = "localhost", port: int = 27017, uri: str = "",live: bool = False):
        """Store connection settings; nothing connects until `connect()`.

        With `live=True` the client connects to `uri`; otherwise to `host`:`port` with a 2-second timeout."""
        super().__init__(name)
        self.host = host
        self.port = port
        self.uri = uri
        self.live = live
    
    def connect(self):
        """Open the client and check the server answers; re-raises the timeout if it doesn't."""
        if self.live == True:
            self.client:  MongoClient = MongoClient(self.uri)
        else:
            self.client: MongoClient = MongoClient(
                host=self.host, port=self.port, serverSelectionTimeoutMS=2000
            )
        try:
            self.client.server_info()
            logger.info(f"Connected to MongoDB instance at {self.host}:{self.port}")
        except errors.ServerSelectionTimeoutError as e:
            logger.critical(f"Failed connecting to local MongoDB instance: {e}")
            raise

    def _get_collection(self, collection_name: str) -> Collection:
        """Helper to dynamically resolve database and collection targets."""
        return self.client[self.name][collection_name]

    def insert_one(
        self, collection_name: str, document: Dict
    ) -> str:
        """Inserts a single document into the specified database and collection."""
        collection = self._get_collection(collection_name)
        result = collection.insert_one(document)
        return str(result.inserted_id)

    def insert_many(
        self, collection_name: str, documents: List[Dict]
    ) -> List[str]:
        """Inserts multiple documents inside a batch array write operation."""
        if not documents:
            return []
        collection = self._get_collection(collection_name)
        result = collection.insert_many(documents)
        return [str(i) for i in result.inserted_ids]

    def upsert_by_field(
        self,  
        collection_name: str,
        query_field: str,
        document: Dict[str, Any],
    ) -> bool:
        """Updates a document matching a query field, or inserts if missing."""
        collection = self._get_collection(collection_name)
        query = {query_field: document.get(query_field)}
        result = collection.update_one(query, {"$set": document}, upsert=True)
        return result.acknowledged

    def find_unique_values(self, collection_name: str, field_name: str, query: Optional[Dict] = None) -> List[Any]:
        """Finds unique values for a specific field, optionally filtered by a query."""
        collection = self._get_collection(collection_name)
        return collection.distinct(field_name, filter=query or {})

    def find_one(
        self, collection_name: str, query: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Finds a single document matching the query parameters."""
        collection = self._get_collection(collection_name)
        return collection.find_one(query, {"_id": 0})

    def find_many(
        self,
        collection_name: str,
        query: Optional[Dict[str, Any]] = None,
        limit: int = 0,
    ) -> List[Dict[str, Any]]:
        """Finds documents matching the query parameter with optional limiting."""
        collection = self._get_collection(collection_name)
        cursor = collection.find(query or {}, {"_id": 0}).limit(limit)
        return list(cursor)

    def last_document(self, collection_name: str, sort_field: str, query: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """The matching document with the highest value in a field, or None."""
        rows = self._get_collection(collection_name).find(query or {}, {"_id": 0}).sort(sort_field, DESCENDING).limit(1)
        return next(iter(rows), None)

    def create_index(
        self,
        collection_name: str,
        fields: List[str],
        *,
        unique: bool = False,
        name: Optional[str] = None,
        descending: bool = False,
    ) -> str:
        """
        Creates an index on the specified collection.

        Parameters
        ----------
        collection_name:
            MongoDB collection to index.

        fields:
            Fields included in the index. Multiple fields create a
            compound index.

        unique:
            Enforce uniqueness across the indexed fields.

        name:
            Optional custom index name.

        descending:
            If True, all indexed fields use descending order.
            Otherwise, ascending order is used.

        Returns
        -------
        str
            Name of the created index.
        """
        collection = self._get_collection(collection_name)

        direction = DESCENDING if descending else ASCENDING
        index_fields = [(field, direction) for field in fields]

        return collection.create_index(
            index_fields,
            unique=unique,
            name=name,
        )
    
    # --- DELETE / CLEANUP OPERATIONS ---

    def delete_many(self, collection_name: str, query: Dict) -> int:
        """Deletes the documents matching a query, and returns how many."""
        return self._get_collection(collection_name).delete_many(query).deleted_count

    def drop_collection(self, collection_name: str) -> bool:
        """Deletes an entire collection and its indexes from a database."""
        try:
            db = self.client[self.name]
            db.drop_collection(collection_name)
            logger.info(f"Dropped collection '{collection_name}' from database '{self.name}'.")
            return True
        except Exception as e:
            logger.error(f"Failed to drop collection '{collection_name}' in '{self.name}': {e}")
            return False

    def clear_database(self) -> bool:
        """Deletes an entire database, wiping out all collections and data instantly."""
        try:
            self.client.drop_database(self.name)
            logger.info(f"Successfully dropped database: '{self.name}'.")
            return True
        except Exception as e:
            logger.error(f"Failed to clear database '{self.name}': {e}")
            return False

    def close(self):
        """Closes the entire underlying connection pool safely."""
        if hasattr(self, "client"):
            self.client.close()
        logger.info("MongoDB client instance closed.")

