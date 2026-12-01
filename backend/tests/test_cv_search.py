"""CV search with a small fake embedder, so the tests need no model download."""
import pytest

from app.services import cv_search

WORDS = ["python", "design", "finance"]
URL = "/skills/employees/search"


@pytest.fixture()
def index(monkeypatch, tmp_path):
    pytest.importorskip("chromadb")
    from chromadb import EmbeddingFunction

    class Fake(EmbeddingFunction):
        embedded: list = []

        def __init__(self):
            pass

        def __call__(self, input):
            Fake.embedded += list(input)
            # one axis per known word, plus one for everything else
            return [[float(w in t.lower()) for w in WORDS] + [0.0 if any(w in t.lower() for w in WORDS) else 1.0]
                    for t in input]

        @staticmethod
        def name():
            return "fake"

        @staticmethod
        def build_from_config(config):
            return Fake()

        def get_config(self):
            return {}

    Fake.embedded = []
    monkeypatch.setattr(cv_search, "_collection", None)
    monkeypatch.setattr(cv_search, "_embedder", Fake)
    monkeypatch.setattr(cv_search.settings, "CHROMA_DIR", tmp_path / "chroma")
    return Fake


def _skill(api, name):
    return api("POST", "/skills/employee-skills/by-name", json={"name": name})


def _names(api, query):
    return [(r["employee_name"], r["matched_on"]) for r in api("POST", URL, json={"query": query})]


def test_finds_people_and_says_why(index, admin, emma, omar):
    _skill(emma, "Python")
    _skill(omar, "Design")
    assert _names(admin, "knows python") == [("Emma Test", ["Skill: Python"])]
    assert _names(admin, "design work") == [("Omar Test", ["Skill: Design"])]


def test_every_kind_of_cv_entry_is_searched(index, admin, emma, omar, data):
    emma("PUT", "/employees/me", json={"summary": "Ten years of finance"})
    omar("POST", "/skills/work-experience", json={
        "company_name": "A", "designation": "Analyst", "start_date": "2018-01-01", "description": "finance reports"})
    assert {n for n, _ in _names(admin, "finance")} == {"Emma Test", "Omar Test"}
    emma("POST", "/skills/certifications", json={"name": "Python Expert", "issuing_organization": "X"})
    project = admin("POST", "/skills/projects", json={"name": "Design system"})
    admin("PUT", f"/skills/projects/{project['id']}/members/{data['emp2']}")
    assert _names(admin, "python")[0][1] == ["Certification: Python Expert"]
    assert _names(admin, "design")[0][1] == ["Project: Design system"]


def test_index_follows_the_database(index, admin, emma, data):
    skill = _skill(emma, "Python")
    assert _names(admin, "python")
    emma("DELETE", f"/skills/employee-skills/{skill['skill_id']}")
    assert _names(admin, "python") == []
    _skill(emma, "Python")
    admin("DELETE", f"/employees/{data['emp']}")
    assert _names(admin, "python") == []
    assert not any(m["employee_id"] == data["emp"] for m in cv_search._collection.get()["metadatas"])


def test_unchanged_entries_are_not_embedded_again(index, admin, emma):
    _skill(emma, "Python")
    _names(admin, "python")
    index.embedded.clear()
    _names(admin, "python")
    assert index.embedded == ["python"]  # only the query


def test_names_contacts_and_pay_are_not_indexed(index, admin, emma):
    emma("PUT", "/employees/me", json={"phone": "555-7777", "address": "Secret Street"})
    _names(admin, "anything")
    stored = " ".join(cv_search._collection.get()["documents"])
    for private in ("Emma", "example.com", "555-7777", "Secret Street", "1000"):
        assert private not in stored


def test_limit_and_empty_result(index, admin, emma, omar):
    _skill(emma, "Python")
    _skill(omar, "Python")
    assert len(admin("POST", URL, json={"query": "python", "limit": 1})) == 1
    assert _names(admin, "finance") == []


@pytest.mark.parametrize("query", ["", "  ", "ab", "   a   ", "x" * 501])
def test_query_validation(admin, query):
    admin("POST", URL, 422, json={"query": query})


def test_admin_only(emma, anon):
    emma("POST", URL, 403, json={"query": "python"})
    anon("POST", URL, 401, json={"query": "python"})


def test_app_works_without_chromadb(admin, monkeypatch):
    import sys
    monkeypatch.setattr(cv_search, "_collection", None)
    monkeypatch.setitem(sys.modules, "chromadb", None)
    body = admin("POST", URL, 503, json={"query": "python"})
    assert "not available" in body["detail"]
    admin("GET", "/skills/projects")
