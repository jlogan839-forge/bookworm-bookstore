# bookworm-bookstore

# Bookworm Bookstore

An online bookstore where users can browse and search books, manage a cart, check out (with or without an account), write reviews, and keep reading lists.

Group 2 project for SWE 6623: Jack Snodgrass, Amara Bush, Sam Corella, Duane Mitchell

## Quickstart (Docker)

With [Docker](https://docs.docker.com/get-docker/) installed and running:

```bash
git clone https://github.com/jlogan839-forge/bookworm-bookstore.git
cd bookworm-bookstore
docker build -t bookworm .
docker run -p 5001:5001 bookworm
```

Then open http://localhost:5001.

To use the AI reading assistant, add your Claude API key when you start the container:

```bash
docker run -p 5001:5001 -e ANTHROPIC_API_KEY=your-key-here bookworm
```

To run without Docker, see [Manual setup](#manual-setup-without-docker).

## Tech stack

- **Frontend:** Angular (presentation layer) with Tailwind CSS
- **Backend:** Python / Flask (routes, business logic, and data access layers)
- **Database:** SQLite via Flask-SQLAlchemy

## Changes from original proposal

- Changed from Google Gemini to Claude API because group already has existing account/access
- Backend port changed from default 5000 to 5001 because macOS uses port 5000 for AirPlay.
- Added 6% sales tax to checkout
-

## Architecture

Client-server with a layered server. The Angular client sends HTTPS/JSON requests to the Flask server, which is split into three layers:

- `backend/app/routes/` – receives requests and returns responses
- `backend/app/services/` – business logic (search, cart, checkout, inventory)
- `backend/app/models/` – data access (Book, Customer, Order, Review, etc.)

Diagrams and requirements are in `docs/`.

## Project structure

```
bookworm-bookstore/
├── backend/        Flask server
├── frontend/       Angular app
├── docs/           Diagrams and requirements
└── README.md
```

## API endpoints

Base URL: http://localhost:5001

| Method | Endpoint                  | Description                                                                                                                                                                                                                                                                                                                                                                                       | Status  |
| ------ | ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| GET    | /api/health               | Check that the server is running                                                                                                                                                                                                                                                                                                                                                                  | Done    |
| GET    | /api/books                | List books, one page at a time. Supports `?q=` (search title, author, ISBN; ISBNs can have hyphens or be ISBN-10), `?genre=`, `?sort=` (`title` (default), `top_rated`, or `best_selling`), `?page=` and `?per_page=` (default 24, max 100), in any combination. Returns `{ items, total, page, perPage, totalPages }`. Each book includes `averageRating` (null if no reviews) and `reviewCount` | Done    |
| GET    | /api/books/genres         | List every genre with its book count: `[{ genre, count }]`                                                                                                                                                                                                                                                                                                                                        | Done    |
| GET    | /api/books/{isbn}         | Get one book's details                                                                                                                                                                                                                                                                                                                                                                            | Done    |
| GET    | /api/books/{isbn}/trailer | Get the book's YouTube trailer                                                                                                                                                                                                                                                                                                                                                                    | Planned |
| GET    | /api/books/{isbn}/reviews | List reviews for a book, newest first                                                                                                                                                                                                                                                                                                                                                             | Done    |
| POST   | /api/books/{isbn}/reviews | Write a review: `{ rating, reviewText }`, 1-5 stars, up to 1000 characters, one per customer per book (needs token)                                                                                                                                                                                                                                                                               | Done    |
| PUT    | /api/reviews/{id}         | Edit your own review (needs token)                                                                                                                                                                                                                                                                                                                                                                | Done    |
| DELETE | /api/reviews/{id}         | Delete your own review (needs token)                                                                                                                                                                                                                                                                                                                                                              | Done    |
| POST   | /api/orders               | Place an order (guest or logged in)                                                                                                                                                                                                                                                                                                                                                               | Done    |
| GET    | /api/orders               | List the logged-in user's orders                                                                                                                                                                                                                                                                                                                                                                  | Planned |
| GET    | /api/orders/{id}          | Get one order's details                                                                                                                                                                                                                                                                                                                                                                           | Done    |
| POST   | /api/auth/register        | Create an account                                                                                                                                                                                                                                                                                                                                                                                 | Done    |
| POST   | /api/auth/login           | Log in                                                                                                                                                                                                                                                                                                                                                                                            | Done    |
| GET    | /api/auth/me              | Get logged in user's profile (needs token)                                                                                                                                                                                                                                                                                                                                                        | Done    |
| GET    | /api/reading-lists        | List the user's reading lists                                                                                                                                                                                                                                                                                                                                                                     | Planned |
| POST   | /api/reading-lists        | Create a reading list                                                                                                                                                                                                                                                                                                                                                                             | Planned |
| POST   | /api/assistant            | Ask the AI reading assistant for recommendations                                                                                                                                                                                                                                                                                                                                                  | Done    |

## Manual setup (without Docker)

If you'd rather not use Docker, or you're working on the code, run the backend and frontend yourself. Code changes then show up right away, without rebuilding an image.

### Prerequisites

- Python 3.9 or newer
- Node.js (LTS version)
- Git

Clone the repo:

```bash
git clone https://github.com/jlogan839-forge/bookworm-bookstore.git
cd bookworm-bookstore
```

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at http://localhost:5001.

#### Tests

With the virtual environment active:

```bash
cd backend
python -m pytest                          # all backend tests
python -m pytest tests/test_reviews.py    # one file
python -m pytest -k top_rated             # tests whose names match
```

Tests use a fresh in-memory database, so they never touch `instance/bookworm.db`. They live in `backend/tests/`, one file per feature (`test_reviews.py`, `test_catalog_search.py`, `test_catalog_sort.py`).

#### Book catalog

The catalog is about 1000 real books in 20 genres from the [Open Library API](https://openlibrary.org/developers/api). They're saved in `backend/app/data/books.json`, and the app loads them into SQLite the first time it starts, so it never needs to reach Open Library itself. Prices and stock counts are made up, because Open Library doesn't have them. Cover images are loaded from Open Library's cover server.

**To reload the catalog** (for example after pulling a new `books.json`), stop the server, delete `backend/instance/bookworm.db`, and run `python run.py` again. This also deletes accounts and orders in your local database.

**To rebuild `books.json`** from Open Library (only needed to change the genres or book count):

```bash
cd backend
python scripts/import_books.py                  # 20 genres x 50 books, about 10-15 minutes
python scripts/import_books.py --per-genre 10   # smaller catalog, a few minutes
```

The genres and their Open Library search queries are in `GENRES` in `backend/app/services/open_library_service.py`.

### Frontend

In a second terminal:

```bash
cd frontend
npm install
npm start
```

The app runs at http://localhost:4200.

#### Tests

```bash
cd frontend
npm test -- --watch=false                                              # all tests, once
npm test -- --watch=false --include src/app/pages/catalog/catalog.spec.ts  # one file
```

Plain `npm test` keeps running and re-runs tests when files change. Unit tests use Vitest in a simulated browser (jsdom), and sit next to the code they test as `*.spec.ts` files. They never call the real backend: HTTP requests are answered by `HttpTestingController`.

## Team workflow

1. **Start from the latest main.** Before starting new work, switch to `main` and pull: `git checkout main` then `git pull`.
2. **Create a feature branch.** Name it after the feature: `feature/cart`, `feature/checkout`, etc. Don't commit directly to `main`.
3. **Commit often** with short, clear messages that start with a verb: "Add cart page," "Fix total calculation."
4. **Open a pull request** when the feature is ready, and request a review from at least one teammate.
5. **Squash and merge.** After approval, merge with **Squash and merge** so each feature becomes one commit on `main`. Delete the branch afterward.
6. **Pull main again** after any merge, so everyone builds on the latest code.

**Frontend conventions**

- Each backend resource gets one types file in `frontend/src/app/api/` and one service in `frontend/src/app/services/` (e.g. `book.ts` + `BookService`). Pages use services; they never call the API directly.
- Types match the API's JSON, not the database. Change both in the same PR.
- Business rules stay in the backend; frontend services only fetch data.
- Full details: [frontend/AGENTS.md](frontend/AGENTS.md#api-access-bookworm-convention).

**Other rules**

- If you install a new Python package, add its name to backend/`requirements.txt` (one per line). Tell the group in chat.
- If you install a new npm package, `package.json` updates automatically. Tell the group in chat.
- Never commit API keys. Keys go in `backend/.env`, which is ignored by Git.
- Record any AI use in the AI usage section of this README.

## Schedule

| Phase                 | Due    |
| --------------------- | ------ |
| Requirements analysis | Oct 11 |
| Design                | Oct 25 |
| Development           | Nov 15 |
| Testing               | Dec 4  |

## AI Usage

- Backend starter and class stubs: Claude (Claude Opus 5.5) wrote the Flask app setup, the Book model, the catalog service, the book routes, the sample data, and stubs for every class and method in our UML diagram. Reviewed and set up by Jack Snodgrass.
- App shell (`feature/app-shell`): Claude (Claude Opus 5.5) wrote the routes, header, footer, dark mode toggle, skip link, and Tailwind theme. Jack Snodgrass entered, reviewed, and tested the code.
- Accounts (`feature/accounts`): Claude (Claude Opus 5.5) walked Jack Snodgrass through the code step by step: Customer.register and Customer.login, the auth service and routes, JWT login tokens, AuthService, the token interceptor, and the login, sign-up, and account pages. Jack entered each piece, fixed errors, and tested it.
- Checkout page (`feature/checkout-page`): Claude (Claude Opus 5.5) wrote the shared CartService, the OrderService, and the checkout page. Jack Snodgrass entered, debugged, and tested them.
- AI reading assistant (`feature/assistant`): Claude (Claude Opus 5.5) walked Jack Snodgrass through the code step by step: the Claude API service, the assistant route, AssistantService, and the chat page. Jack entered, debugged, and tested it.
- Catalog page (`feature/catalog`): Claude Code (Claude Opus 5.5) generated the catalog page, book card component, `BookService`, `Book` API type, their unit tests, and the frontend conventions sections in this README and `frontend/AGENTS.md`, based on a plan reviewed by Sam Corella.
- Payment and checkout design by Amara Bush: 6% sales tax, validation, transaction IDs. Adapted into our model/service/route structure with Claude Code, Opus 5.5.
- Book catalog import (`feature/book-import`): Claude Code (Claude Opus 5.5) wrote the Open Library importer, the `import_books.py` script, the JSON-based seeding, the assistant's random catalog sample, and the Book catalog section of this README, based on a plan reviewed by Sam Corella.
- Catalog pagination (`feature/catalog-pagination`): Claude Code (Claude Opus 5.5) wrote the combined search and genre filter, pagination, and genres endpoint in the backend, the matching `BookService`, `Book` API type, and catalog page changes, their unit tests, and the API table updates in this README, based on a plan reviewed by Sam Corella.
- Book reviews (`feature/reviews`): Claude Code (Claude Opus 5.5) implemented `submit_review`, `edit_review`, and `delete_review`, the review service and endpoints, average ratings on book responses, the backend pytest setup and tests, the book detail page with the review form, the star rating component, `ReviewService`, the `Review` API type, their unit tests, and the README updates, based on a plan reviewed by Sam Corella.
- Catalog and reviews testing (`test/catalog-reviews`): Claude Code (Claude Opus 5.5) checked the catalog and review features against FR-01, FR-11, FR-12, and FR-14, wrote requirement-based tests, fixed the defects they found (ISBN search with hyphens or ISBN-10, average-rating rounding, descriptions on catalog cards, top rated / best seller sorting), and wrote the test instructions in this README.
- Docker image: Claude Code (Claude Opus 5.5) wrote the `Dockerfile`, `.dockerignore`, the Flask code that serves the built frontend in Docker, and the Docker section of this README.
