"""Catalog business logic, matching the Catalog class in the UML diagram.

Routes call these functions; these functions use the models.
Routes should never query the database directly.
"""
import re

from sqlalchemy import func

from app.extensions import db
from app.models import Book

DEFAULT_PER_PAGE = 24  # fills the catalog's 4-column grid evenly
MAX_PER_PAGE = 100


def get_book(isbn):
    return db.session.get(Book, isbn)


def _escape_like(text):
    """Make % and _ in user input match literally instead of acting as wildcards."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _isbn_search_terms(query):
    """ISBN forms to search for when the query looks like an ISBN, else [].

    ISBNs are stored as 13 digits with no hyphens, but people type them the way they're
    printed: "978-0-441-17271-9", "978 0441 172719", or the older 10-digit "0-441-17271-7".
    """
    if not re.fullmatch(r"[\d\s-]+[\dXx]", query):
        return []
    digits = re.sub(r"[\s-]", "", query).upper()
    terms = [digits]
    if re.fullmatch(r"\d{9}[\dX]", digits):
        terms.append(_isbn10_to_isbn13(digits))
    return terms


def _isbn10_to_isbn13(isbn10):
    """Every ISBN-10 has an ISBN-13: "978" + its first 9 digits + a new check digit."""
    core = "978" + isbn10[:9]
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(core))
    return core + str((10 - total % 10) % 10)


def find_books(query=None, genre=None, page=1, per_page=DEFAULT_PER_PAGE):
    """FR-01 search and FR-02 browse by genre, together, one page at a time.

    - query: matches ISBN, title, or author (case-insensitive, partial). ISBNs can be
      typed with hyphens or spaces, or as an ISBN-10.
    - genre: exact genre name (case-insensitive)
    Either, both, or neither can be given. Returns a Flask-SQLAlchemy Pagination;
    a page past the end has no items rather than raising an error.
    """
    books = Book.query
    if query:
        pattern = f"%{_escape_like(query)}%"
        matches = (
            Book.isbn.ilike(pattern, escape="\\")
            | Book.title.ilike(pattern, escape="\\")
            | Book.author.ilike(pattern, escape="\\")
        )
        for isbn in _isbn_search_terms(query):
            matches |= Book.isbn.contains(isbn, autoescape=True)
        books = books.filter(matches)
    if genre:
        books = books.filter(func.lower(Book.genre) == genre.lower())

    return books.order_by(Book.title, Book.isbn).paginate(
        page=page, per_page=per_page, max_per_page=MAX_PER_PAGE, error_out=False
    )


def get_genres():
    """Every genre in the catalog with how many books it has, sorted by name."""
    rows = (
        db.session.query(Book.genre, func.count(Book.isbn))
        .group_by(Book.genre)
        .order_by(Book.genre)
        .all()
    )
    return [{"genre": genre, "count": count} for genre, count in rows]


def filter_by_top_rated():
    """FR-14: placeholder until the Review model exists."""
    raise NotImplementedError("Add once the Review model is built")
