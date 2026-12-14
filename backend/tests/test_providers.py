import asyncio

from app.data.providers import PROVIDERS
from app.db import providers as repo
from fakes import FakeDB


def run(coro):
    return asyncio.run(coro)


def test_seed_creates_all_five_providers():
    db = FakeDB()
    run(repo.seed(db))
    assert len(db["providers"].docs) == 5
    assert all(d["enabled"] is True for d in db["providers"].docs)


def test_seed_is_idempotent():
    db = FakeDB()
    run(repo.seed(db))
    run(repo.seed(db))
    assert len(db["providers"].docs) == 5


def test_seed_refreshes_info_but_keeps_a_disabled_flag():
    db = FakeDB()
    run(repo.seed(db))
    groq = next(d for d in db["providers"].docs if d["id"] == "groq")
    groq["enabled"] = False
    groq["description"] = "stale text"

    run(repo.seed(db))

    groq = next(d for d in db["providers"].docs if d["id"] == "groq")
    assert groq["enabled"] is False  # switching a provider off in the database sticks
    assert groq["description"] != "stale text"  # info is refreshed from code


def test_list_is_ordered_and_skips_disabled():
    db = FakeDB()
    run(repo.seed(db))
    next(d for d in db["providers"].docs if d["id"] == "gemini")["enabled"] = False

    ids = [p["id"] for p in run(repo.list_providers(db))]

    assert ids == ["groq", "openrouter", "openai", "anthropic"]


def test_get_provider_found_missing_and_disabled():
    db = FakeDB()
    run(repo.seed(db))
    assert run(repo.get_provider(db, "openai"))["name"] == "OpenAI"
    assert run(repo.get_provider(db, "nope")) is None

    next(d for d in db["providers"].docs if d["id"] == "openai")["enabled"] = False
    assert run(repo.get_provider(db, "openai")) is None


def test_seed_data_is_valid():
    ids = [p["id"] for p in PROVIDERS]
    assert len(ids) == len(set(ids)) == 5
    for p in PROVIDERS:
        assert p["key_url"].startswith("https://")
        assert p["key_placeholder"]
        assert p["models"]


def test_every_provider_has_instructions():
    for p in PROVIDERS:
        assert len(p["instructions"]) >= 3
