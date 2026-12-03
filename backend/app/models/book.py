"""Book model, matching the Book class in the UML diagram."""
from decimal import ROUND_HALF_UP, Decimal

from app.extensions import db


class Book(db.Model):
    __tablename__ = "book"

    isbn = db.Column(db.String(13), primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(200), nullable=False)
    genre = db.Column(db.String(50), nullable=False)
    publication_year = db.Column(db.Integer)
    price = db.Column(db.Float, nullable=False)
    stock_qty = db.Column(db.Integer, nullable=False, default=0)
    description = db.Column(db.Text)
    cover_url = db.Column(db.String(500))

    def get_details(self, rating=None):
        """Return the book as a dictionary for JSON responses.

        rating is (average, count) from review_service.rating_summaries(), or None
        when the book has no reviews.
        """
        average, count = rating if rating else (None, 0)
        return {
            "isbn": self.isbn,
            "title": self.title,
            "author": self.author,
            "genre": self.genre,
            "publicationYear": self.publication_year,
            "price": self.price,
            "stockQty": self.stock_qty,
            "inStock": self.check_availability(),
            "description": self.description,
            "coverUrl": self.cover_url,
            # FR-12: average star rating, 1 decimal place. None means no reviews yet.
            "averageRating": _one_decimal(average) if average is not None else None,
            "reviewCount": count,
        }

    def check_availability(self):
        """FR-07: a book with zero stock is out of stock."""
        return self.stock_qty > 0

    def update_stock(self, change):
        """Add or subtract stock. Stock can't go below zero."""
        self.stock_qty = max(0, self.stock_qty + change)

    def update_price(self, new_price):
        if new_price < 0:
            raise ValueError("Price can't be negative")
        self.price = new_price


def _one_decimal(number):
    """Round to 1 decimal place with halves going up (4.25 -> 4.3, 4.75 -> 4.8).

    Python's round() rounds halves to the nearest even digit, so it turns 4.25 into 4.2
    but 4.75 into 4.8.
    """
    return float(Decimal(str(number)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
