"""Heterogeneous storage plane subsystem for GovRAG."""

from server.storage.base import IngestionResult, StorageAdapter
from server.storage.chunking import ChunkingService
from server.storage.document_storage import DocumentStorageAdapter
from server.storage.record_storage import RecordStorageAdapter
from server.storage.transaction_log_storage import TransactionLogStorageAdapter


def get_storage_adapter(data_plane: str) -> StorageAdapter:
    """Factory to retrieve the storage engine for a given data plane."""
    plane = data_plane.lower().strip()
    if plane in ("document", "docs", "unstructured"):
        return DocumentStorageAdapter()
    elif plane in ("record", "records", "structured_records", "structured"):
        return RecordStorageAdapter()
    elif plane in ("transaction_log", "transaction_logs", "transactions", "logs"):
        return TransactionLogStorageAdapter()
    else:
        raise ValueError(
            f"Unsupported data plane '{data_plane}'. Must be one of: 'document', 'record', 'transaction_log'"
        )


__all__ = [
    "StorageAdapter",
    "IngestionResult",
    "ChunkingService",
    "DocumentStorageAdapter",
    "RecordStorageAdapter",
    "TransactionLogStorageAdapter",
    "get_storage_adapter",
]

