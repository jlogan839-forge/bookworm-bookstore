"""Catalog business logic, matching the Catalog class in the UML diagram.

Routes call these functions; these functions use the models.
Routes should never query the database directly.
"""
import re

from sqlalchemy import func

from app.extensions import db
from app.models import Book, Order, OrderItem, Review

DEFAULT_PER_PAGE = 24  # fills the catalog's 4-column grid evenly
MAX_PER_PAGE = 100

# FR-14: ways to order results. Anything else means the default, by title.
SORT_TITLE = "title"
SORT_TOP_RATED = "top_rated"
SORT_BEST_SELLING = "best_selling"
SORTS = (SORT_TITLE, SORT_TOP_RATED, SORT_BEST_SELLING)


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


def find_books(query=None, genre=None, page=1, per_page=DEFAULT_PER_PAGE, sort=SORT_TITLE):
    """FR-01 search, FR-02 browse by genre, and FR-14 sort, together, one page at a time.

    - query: matches ISBN, title, or author (case-insensitive, partial). ISBNs can be
      typed with hyphens or spaces, or as an ISBN-10.
    - genre: exact genre name (case-insensitive)
    - sort: "title" (default), "top_rated", or "best_selling"; see SORTS
    Any combination can be given. Returns a Flask-SQLAlchemy Pagination;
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

    books = _sorted(books, sort)
    return books.paginate(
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


def filter_by_top_rated(page=1, per_page=DEFAULT_PER_PAGE):
    """FR-14: the whole catalog, highest average rating first (UML Catalog method)."""
    return find_books(page=page, per_page=per_page, sort=SORT_TOP_RATED)


def _sorted(books, sort):
    """Order the query for FR-14. Ties, and the default, go by title, then ISBN.

    Sorting happens in the database, before paging, so page 1 really holds the
    top-rated or best-selling books of the whole catalog.
    """
    if sort == SORT_TOP_RATED:
        ratings = (
            db.session.query(
                Review.isbn,
                func.avg(Review.rating).label("average"),
                func.count(Review.review_id).label("count"),
            )
            .group_by(Review.isbn)
            .subquery()
        )
        books = books.outerjoin(ratings, ratings.c.isbn == Book.isbn).order_by(
            ratings.c.average.is_(None),  # books with no reviews go last
            ratings.c.average.desc(),
            ratings.c.count.desc(),       # 5.0 from 10 reviews beats 5.0 from 1
        )
    elif sort == SORT_BEST_SELLING:
        sales = (
            db.session.query(OrderItem.isbn, func.sum(OrderItem.quantity).label("sold"))
            .join(Order, Order.order_id == OrderItem.order_id)
            .filter(Order.status != "Cancelled")
            .group_by(OrderItem.isbn)
            .subquery()
        )
        books = books.outerjoin(sales, sales.c.isbn == Book.isbn).order_by(
            func.coalesce(sales.c.sold, 0).desc()
        )
    return books.order_by(Book.title, Book.isbn)
