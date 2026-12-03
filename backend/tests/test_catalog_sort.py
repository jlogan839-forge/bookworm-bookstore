"""FR-14: sort the catalog by top rated or best seller."""
import pytest

from app.extensions import db
from app.models import Book, Order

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


def post_review(client, headers, isbn, rating):
    res = client.post(f"/api/books/{isbn}/reviews", headers=headers,
                      json={"rating": rating, "reviewText": "Review."})
    assert res.status_code == 201, res.get_json()


def buy(client, isbn, quantity):
    res = client.post("/api/orders", json={
        "email": "guest@example.com",
        "cardholderName": "Guest",
        "cardNumber": "4242424242424242",
        "address": {"street": "1 Main St", "city": "Atlanta", "state": "GA", "zip": "30301"},
        "items": [{"isbn": isbn, "quantity": quantity}],
    })
    assert res.status_code == 201, res.get_json()
    return res.get_json()


def test_top_rated_sorts_highest_average_first_and_unrated_last(client, register, more_books):
    post_review(client, register("Ada"), HOBBIT, 5)
    post_review(client, register("Bob"), DUNE, 3)
    post_review(client, register("Cy"), DUNE, 4)
    # Hobbit 5.0, Dune 3.5, 1984 no reviews
    assert titles(client.get("/api/books?sort=top_rated")) == ["The Hobbit", "Dune", "1984"]


def test_top_rated_applies_across_pages(client, register, more_books):
    post_review(client, register("Ada"), HOBBIT, 5)
    post_review(client, register("Bob"), NINETEEN, 2)
    assert titles(client.get("/api/books?sort=top_rated&per_page=1")) == ["The Hobbit"]
    assert titles(client.get("/api/books?sort=top_rated&per_page=1&page=2")) == ["1984"]


def test_best_sellers_sort_by_copies_sold(client, more_books):
    buy(client, DUNE, 1)
    buy(client, NINETEEN, 2)
    buy(client, NINETEEN, 1)
    buy(client, HOBBIT, 2)
    # 1984: 3 sold, Hobbit: 2, Dune: 1
    assert titles(client.get("/api/books?sort=best_selling")) == ["1984", "The Hobbit", "Dune"]


def test_cancelled_orders_do_not_count_as_sales(client):
    cancelled = buy(client, DUNE, 3)
    buy(client, HOBBIT, 1)
    order = db.session.get(Order, cancelled["orderId"])
    order.status = "Cancelled"
    db.session.commit()
    assert titles(client.get("/api/books?sort=best_selling")) == ["The Hobbit", "Dune"]


def test_sort_works_with_search_and_genre(client, register):
    post_review(client, register("Ada"), HOBBIT, 5)
    res = client.get("/api/books?sort=top_rated&genre=Fantasy&q=hobbit")
    assert titles(res) == ["The Hobbit"]


def test_unknown_sort_falls_back_to_title_order(client, more_books):
    assert titles(client.get("/api/books?sort=nonsense")) == ["1984", "Dune", "The Hobbit"]
