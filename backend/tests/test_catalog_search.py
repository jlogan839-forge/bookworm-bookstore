"""FR-01: search the catalog by ISBN, title, or author."""
import pytest

from app.extensions import db
from app.models import Book

DUNE = "9780441172719"    # ISBN-10: 0441172717
HOBBIT = "9780547928227"
NINETEEN = "9780451524935"  # "1984": a title made of digits


@pytest.fixture
def more_books(app):
    db.session.add(Book(isbn=NINETEEN, title="1984", author="George Orwell",
                        genre="Fiction", price=9.99, stock_qty=20))
    db.session.commit()


def titles(res):
    assert res.status_code == 200, res.get_json()
    return [book["title"] for book in res.get_json()["items"]]


@pytest.mark.parametrize("q", [DUNE, "978-0-441-17271-9", "978 0441 172719"])
def test_search_by_isbn_with_or_without_hyphens(client, q):
    assert titles(client.get("/api/books", query_string={"q": q})) == ["Dune"]


def test_search_by_isbn_10(client):
    assert titles(client.get("/api/books", query_string={"q": "0-441-17271-7"})) == ["Dune"]


def test_number_search_still_matches_titles(client, more_books):
    assert titles(client.get("/api/books", query_string={"q": "1984"})) == ["1984"]
