"""Pruebas unitarias de JSONStorage."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from nexora.core.exceptions import (
    DuplicateRecordError,
    RecordNotFoundError,
    StorageCorruptedError,
)
from nexora.infrastructure.persistence import Collection, JSONStorage


@pytest.fixture
def storage(tmp_path: Path) -> JSONStorage:
    storage = JSONStorage(tmp_path)
    storage.initialize()
    return storage


# ---------------------------------------------------------------- inicialización


def test_initialize_creates_one_file_per_collection(tmp_path: Path, storage: JSONStorage) -> None:
    for collection in Collection:
        data = json.loads((tmp_path / f"{collection.value}.json").read_text(encoding="utf-8"))
        assert data["schema_version"] == 1
        assert data["records"] == []


def test_initialize_keeps_existing_data(tmp_path: Path, storage: JSONStorage) -> None:
    storage.insert(Collection.SOURCES, {"name": "El Tiempo"})

    JSONStorage(tmp_path).initialize()

    assert len(storage.list_all(Collection.SOURCES)) == 1


# --------------------------------------------------------------------- inserción


def test_insert_assigns_id_and_persists(tmp_path: Path, storage: JSONStorage) -> None:
    created = storage.insert(Collection.SOURCES, {"name": "El Tiempo", "type": "rss"})

    assert isinstance(created["id"], str)
    # Una instancia nueva lee lo mismo desde el disco.
    assert JSONStorage(tmp_path).get(Collection.SOURCES, created["id"]) == created


def test_insert_keeps_given_id(storage: JSONStorage) -> None:
    created = storage.insert(Collection.SOURCES, {"id": "fuente-1", "name": "CNN"})
    assert created["id"] == "fuente-1"


def test_insert_duplicate_id_raises(storage: JSONStorage) -> None:
    storage.insert(Collection.SOURCES, {"id": "fuente-1"})

    with pytest.raises(DuplicateRecordError):
        storage.insert(Collection.SOURCES, {"id": "fuente-1"})


def test_insert_preserves_unicode(tmp_path: Path, storage: JSONStorage) -> None:
    storage.insert(Collection.USERS, {"name": "Maicol", "keywords": ["fútbol", "tecnología"]})

    raw = (tmp_path / "users.json").read_text(encoding="utf-8")
    assert "fútbol" in raw


# ----------------------------------------------------------------------- lectura


def test_get_missing_raises(storage: JSONStorage) -> None:
    with pytest.raises(RecordNotFoundError):
        storage.get(Collection.USERS, "no-existe")


def test_find_filters_by_exact_match(storage: JSONStorage) -> None:
    storage.insert(Collection.USERS, {"name": "Ana", "role": "admin"})
    storage.insert(Collection.USERS, {"name": "Luis", "role": "subscriber"})
    storage.insert(Collection.USERS, {"name": "Sara", "role": "subscriber"})

    subscribers = storage.find(Collection.USERS, role="subscriber")

    assert {user["name"] for user in subscribers} == {"Luis", "Sara"}


def test_find_ignores_records_without_the_field(storage: JSONStorage) -> None:
    storage.insert(Collection.USERS, {"name": "Ana"})
    assert storage.find(Collection.USERS, role=None) == []


# ------------------------------------------------------------------ actualización


def test_update_merges_changes(storage: JSONStorage) -> None:
    created = storage.insert(Collection.SOURCES, {"name": "CNN", "enabled": True})

    updated = storage.update(Collection.SOURCES, created["id"], {"enabled": False})

    assert updated == {"id": created["id"], "name": "CNN", "enabled": False}
    assert storage.get(Collection.SOURCES, created["id"]) == updated


def test_update_cannot_change_id(storage: JSONStorage) -> None:
    created = storage.insert(Collection.SOURCES, {"name": "CNN"})

    with pytest.raises(ValueError):
        storage.update(Collection.SOURCES, created["id"], {"id": "otro"})


def test_update_missing_raises(storage: JSONStorage) -> None:
    with pytest.raises(RecordNotFoundError):
        storage.update(Collection.SOURCES, "no-existe", {"name": "x"})


# ----------------------------------------------------------------------- borrado


def test_delete_removes_record(storage: JSONStorage) -> None:
    created = storage.insert(Collection.SOURCES, {"name": "CNN"})

    storage.delete(Collection.SOURCES, created["id"])

    assert storage.list_all(Collection.SOURCES) == []


def test_delete_missing_raises(storage: JSONStorage) -> None:
    with pytest.raises(RecordNotFoundError):
        storage.delete(Collection.SOURCES, "no-existe")


# ------------------------------------------------------------------ replace_all


def test_replace_all_replaces_collection(storage: JSONStorage) -> None:
    storage.insert(Collection.ARTICLES, {"title": "Noticia de ayer"})

    storage.replace_all(Collection.ARTICLES, [{"title": "Hoy 1"}, {"title": "Hoy 2"}])

    titles = {article["title"] for article in storage.list_all(Collection.ARTICLES)}
    assert titles == {"Hoy 1", "Hoy 2"}


def test_replace_all_with_duplicate_ids_raises_and_keeps_data(storage: JSONStorage) -> None:
    storage.insert(Collection.ARTICLES, {"id": "a", "title": "Original"})

    with pytest.raises(DuplicateRecordError):
        storage.replace_all(Collection.ARTICLES, [{"id": "x"}, {"id": "x"}])

    assert storage.get(Collection.ARTICLES, "a")["title"] == "Original"


# ------------------------------------------------------------ archivos corruptos


def test_corrupted_file_raises_and_is_not_overwritten(tmp_path: Path, storage: JSONStorage) -> None:
    path = tmp_path / "users.json"
    path.write_text("{ esto no es json", encoding="utf-8")

    with pytest.raises(StorageCorruptedError):
        storage.list_all(Collection.USERS)
    with pytest.raises(StorageCorruptedError):
        storage.insert(Collection.USERS, {"name": "Ana"})

    assert path.read_text(encoding="utf-8") == "{ esto no es json"


def test_initialize_fails_on_corrupted_file(tmp_path: Path) -> None:
    (tmp_path / "users.json").write_text('{"records": "no es lista"}', encoding="utf-8")

    with pytest.raises(StorageCorruptedError):
        JSONStorage(tmp_path).initialize()


def test_unsupported_schema_version_raises(tmp_path: Path, storage: JSONStorage) -> None:
    (tmp_path / "users.json").write_text(
        '{"schema_version": 99, "records": []}', encoding="utf-8"
    )

    with pytest.raises(StorageCorruptedError):
        storage.list_all(Collection.USERS)


# ------------------------------------------------------------------- concurrencia


def test_concurrent_inserts_do_not_lose_records(storage: JSONStorage) -> None:
    total = 50

    with ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(lambda i: storage.insert(Collection.ARTICLES, {"n": i}), range(total)))

    records = storage.list_all(Collection.ARTICLES)
    assert sorted(record["n"] for record in records) == list(range(total))


def test_no_temporary_files_are_left(tmp_path: Path, storage: JSONStorage) -> None:
    for i in range(5):
        storage.insert(Collection.ARTICLES, {"n": i})

    assert list(tmp_path.glob("*.tmp")) == []