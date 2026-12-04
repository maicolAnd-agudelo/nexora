"""Implementación de BaseStorage sobre archivos JSON locales."""

import json
import os
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from filelock import FileLock

from nexora.core.exceptions import (
    DuplicateRecordError,
    RecordNotFoundError,
    StorageCorruptedError,
)
from nexora.infrastructure.persistence.base import BaseStorage, Record
from nexora.infrastructure.persistence.collections import Collection

SCHEMA_VERSION = 1


class JSONStorage(BaseStorage):
    """Un archivo JSON por colección, con bloqueo por archivo y escritura atómica.

    Formato de cada archivo:
        {"schema_version": 1, "updated_at": "...", "records": [...]}

    `initialize()` debe llamarse antes de cualquier otra operación.
    """

    def __init__(self, data_dir: Path, lock_timeout: float = 10.0) -> None:
        self._data_dir = data_dir
        self._locks_dir = data_dir / ".locks"
        self._locks = {
            collection: FileLock(self._locks_dir / f"{collection.value}.lock", timeout=lock_timeout)
            for collection in Collection
        }

    # ------------------------------------------------------------------ público

    def initialize(self) -> None:
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._locks_dir.mkdir(exist_ok=True)

        for collection in Collection:
            with self._locks[collection]:
                if self._path(collection).exists():
                    self._read(collection)  # Falla si el archivo está corrupto.
                else:
                    self._write(collection, [])

    def list_all(self, collection: Collection) -> list[Record]:
        with self._locks[collection]:
            return self._read(collection)

    def find(self, collection: Collection, **filters: Any) -> list[Record]:
        return [
            record
            for record in self.list_all(collection)
            if all(key in record and record[key] == value for key, value in filters.items())
        ]

    def get(self, collection: Collection, record_id: str) -> Record:
        records = self.list_all(collection)
        return records[self._index_of(records, collection, record_id)]

    def insert(self, collection: Collection, record: Record) -> Record:
        new_record = {**record, "id": record.get("id") or self._new_id()}

        with self._locks[collection]:
            records = self._read(collection)
            if any(existing["id"] == new_record["id"] for existing in records):
                raise DuplicateRecordError(collection.value, new_record["id"])
            records.append(new_record)
            self._write(collection, records)

        return new_record

    def update(self, collection: Collection, record_id: str, changes: Record) -> Record:
        if "id" in changes and changes["id"] != record_id:
            raise ValueError("No se puede cambiar el id de un registro.")

        with self._locks[collection]:
            records = self._read(collection)
            index = self._index_of(records, collection, record_id)
            updated = {**records[index], **changes, "id": record_id}
            records[index] = updated
            self._write(collection, records)

        return updated

    def delete(self, collection: Collection, record_id: str) -> None:
        with self._locks[collection]:
            records = self._read(collection)
            index = self._index_of(records, collection, record_id)
            del records[index]
            self._write(collection, records)

    def replace_all(self, collection: Collection, records: list[Record]) -> None:
        prepared = [{**record, "id": record.get("id") or self._new_id()} for record in records]

        seen: set[str] = set()
        for record in prepared:
            if record["id"] in seen:
                raise DuplicateRecordError(collection.value, record["id"])
            seen.add(record["id"])

        with self._locks[collection]:
            self._write(collection, prepared)

    # ----------------------------------------------------------------- privado

    def _path(self, collection: Collection) -> Path:
        return self._data_dir / f"{collection.value}.json"

    @staticmethod
    def _new_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def _index_of(records: list[Record], collection: Collection, record_id: str) -> int:
        for index, record in enumerate(records):
            if record["id"] == record_id:
                return index
        raise RecordNotFoundError(collection.value, record_id)

    def _read(self, collection: Collection) -> list[Record]:
        path = self._path(collection)
        if not path.exists():
            return []

        try:
            with path.open(encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise StorageCorruptedError(path, f"JSON inválido ({exc})") from exc

        if not isinstance(data, dict) or not isinstance(data.get("records"), list):
            raise StorageCorruptedError(path, "no contiene la lista 'records'")

        version = data.get("schema_version")
        if version != SCHEMA_VERSION:
            raise StorageCorruptedError(
                path, f"schema_version {version!r} no compatible (se esperaba {SCHEMA_VERSION})"
            )

        records = data["records"]
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("id"), str):
                raise StorageCorruptedError(path, "contiene registros sin un 'id' válido")

        return records

    def _write(self, collection: Collection, records: list[Record]) -> None:
        envelope = {
            "schema_version": SCHEMA_VERSION,
            "updated_at": datetime.now(UTC).isoformat(),
            "records": records,
        }

        # Se escribe en un temporal de la misma carpeta y se reemplaza de forma atómica:
        # si el proceso se interrumpe, el archivo original queda intacto.
        fd, tmp_name = tempfile.mkstemp(
            dir=self._data_dir, prefix=f".{collection.value}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(envelope, file, ensure_ascii=False, indent=2)
                file.flush()
                os.fsync(file.fileno())
            os.replace(tmp_name, self._path(collection))
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise
