"""Reading assistant: input rules, and handling of Claude's replies.

The real Claude API is never called. A stub (FakeClaude) replaces it, so the tests
are free, need no internet or key, and get the same reply every time (Module 8,
stubs and drivers).
"""
from types import SimpleNamespace

import anthropic
import httpx
import pytest

from app.extensions import db
from app.models import Book

DUNE = "9780441172719"
HOBBIT = "9780547928227"


class FakeClaude:
    """Stub for anthropic.Anthropic: returns a fixed reply and records what it was sent."""

    def __init__(self):
        self.reply_text = '{"reply": "Happy reading!", "recommendations": []}'
        self.error = None
        self.calls = []
        self.messages = self  # so client.messages.create(...) works

    def __call__(self):  # anthropic.Anthropic() returns this same stub
        return self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.reply_text)])


@pytest.fixture
def claude(monkeypatch):
    """Swap the real Claude client for the stub, and set a fake key."""
    fake = FakeClaude()
    monkeypatch.setattr(anthropic, "Anthropic", fake)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    return fake


def ask(client, message):
    return client.post("/api/assistant", json={"message": message})


# --- Input rules (checked before Claude is ever called) ---

# AI-01: Equivalence class, missing input
def test_empty_message_is_rejected(client, claude):
    res = ask(client, "")
    assert res.status_code == 400
    assert "Type a question" in res.get_json()["error"]
    assert claude.calls == []


# AI-02: Equivalence class, whitespace-only input
def test_message_of_only_spaces_is_rejected(client, claude):
    assert ask(client, "   ").status_code == 400
    assert claude.calls == []


# AI-03: Boundary value, exactly at the 500-character limit
def test_message_of_500_characters_is_accepted(client, claude):
    assert ask(client, "a" * 500).status_code == 200
    assert len(claude.calls) == 1


# AI-04: Boundary value, just over the limit
def test_message_of_501_characters_is_rejected(client, claude):
    res = ask(client, "a" * 501)
    assert res.status_code == 400
    assert "500 characters" in res.get_json()["error"]
    assert claude.calls == []


# AI-05: Equivalence class, assistant not configured
def test_missing_api_key_gives_friendly_error(client, claude, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    res = ask(client, "Any good fantasy?")
    assert res.status_code == 400
    assert "isn't set up" in res.get_json()["error"]
    assert claude.calls == []


# --- Handling Claude's reply (stubbed) ---

# AI-06: Stub returns a valid recommendation
def test_recommendation_uses_real_title_and_author_from_database(client, claude):
    claude.reply_text = (
        '{"reply": "Try this!", "recommendations": '
        f'[{{"isbn": "{DUNE}", "reason": "Epic science fiction."}}]}}'
    )
    res = ask(client, "I like space stories")
    assert res.status_code == 200
    body = res.get_json()
    assert body["reply"] == "Try this!"
    assert body["recommendations"] == [{
        "isbn": DUNE, "title": "Dune", "author": "Frank Herbert",
        "reason": "Epic science fiction.",
    }]


# AI-07: Stub recommends a book that isn't in the catalog
def test_books_not_in_catalog_are_dropped(client, claude):
    claude.reply_text = (
        '{"reply": "Here you go.", "recommendations": ['
        f'{{"isbn": "{DUNE}", "reason": "Real."}}, '
        '{"isbn": "0000000000", "reason": "Made up."}]}'
    )
    isbns = [r["isbn"] for r in ask(client, "Anything").get_json()["recommendations"]]
    assert isbns == [DUNE]


# AI-08: Stub replies with plain text instead of JSON
def test_reply_that_is_not_json_is_returned_as_plain_text(client, claude):
    claude.reply_text = "You might enjoy Dune."
    body = ask(client, "Anything").get_json()
    assert body == {"reply": "You might enjoy Dune.", "recommendations": []}


# AI-09: Stub raises an API error (Claude down, no credit, etc.)
def test_api_error_gives_friendly_message(client, claude):
    claude.error = anthropic.APIError(
        "Service unavailable",
        request=httpx.Request("POST", "https://api.anthropic.com/v1/messages"),
        body=None,
    )
    res = ask(client, "Anything")
    assert res.status_code == 400
    assert "unavailable right now" in res.get_json()["error"]


# AI-10: White box, out-of-stock books are never sent to Claude
def test_out_of_stock_books_are_not_sent_to_claude(client, claude):
    db.session.add(Book(isbn="9780307588371", title="Gone Girl", author="Gillian Flynn",
                        genre="Mystery", price=16.99, stock_qty=0))
    db.session.commit()
    ask(client, "Anything")
    sent = claude.calls[0]["messages"][0]["content"]
    assert "Dune" in sent
    assert "Gone Girl" not in sent


# AI-11: Stub wraps its JSON in extra text (a common model habit)
def test_json_wrapped_in_extra_text_is_still_read(client, claude):
    claude.reply_text = (
        'Sure! ```json\n{"reply": "Try this.", "recommendations": '
        f'[{{"isbn": "{HOBBIT}", "reason": "Classic."}}]}}\n```'
    )
    body = ask(client, "Anything").get_json()
    assert [r["isbn"] for r in body["recommendations"]] == [HOBBIT]


# AI-12: Stub returns "recommendations": null when nothing fits
def test_null_recommendations_list_is_handled(client, claude):
    claude.reply_text = '{"reply": "Nothing fits, try Mystery.", "recommendations": null}'
    res = ask(client, "Cookbooks?")
    assert res.status_code == 200
    assert res.get_json() == {"reply": "Nothing fits, try Mystery.", "recommendations": []}