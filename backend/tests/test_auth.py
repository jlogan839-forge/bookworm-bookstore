"""FR-09 accounts and NFR-04 password security: register, log in, and /me."""
import pytest

from app.models import Customer


def register(client, name="Ada", email="ada@example.com", password="password123"):
    return client.post("/api/auth/register",
                       json={"name": name, "email": email, "password": password})


def login(client, email="ada@example.com", password="password123"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# --- Registering ---

# A-01: Equivalence class, valid input
def test_register_with_valid_details_returns_token(client):
    res = register(client)
    assert res.status_code == 201
    body = res.get_json()
    assert body["token"]
    assert body["customer"]["email"] == "ada@example.com"
    assert "password" not in body["customer"]
    assert "passwordHash" not in body["customer"]


# A-02: Equivalence class, missing data (3 cases)
@pytest.mark.parametrize("missing", ["name", "email", "password"])
def test_register_with_a_missing_field_is_rejected(client, missing):
    details = {"name": "Ada", "email": "ada@example.com", "password": "password123"}
    details[missing] = None
    res = register(client, **details)
    assert res.status_code == 400
    assert "error" in res.get_json()


# A-03: Equivalence class, invalid email format
def test_register_with_invalid_email_is_rejected(client):
    assert register(client, email="adaexample.com").status_code == 400


# A-04: Equivalence class, existing account
def test_register_same_email_twice_is_rejected(client):
    assert register(client).status_code == 201
    res = register(client)
    assert res.status_code == 400
    assert "already exists" in res.get_json()["error"]


# A-05 to A-07: Boundary values for the 8-character password minimum
@pytest.mark.parametrize("password, expected_status", [
    ("a" * 7, 400),   # just under the minimum
    ("a" * 8, 201),   # exactly the minimum
    ("a" * 9, 201),   # just over the minimum
])
def test_password_length_boundary(client, password, expected_status):
    assert register(client, password=password).status_code == expected_status


# A-08: Equivalence class, same email in a different case
def test_email_is_not_case_sensitive(client):
    assert register(client, email="Ada@Example.com").status_code == 201
    res = register(client, email="ada@example.com")
    assert res.status_code == 400
    assert "already exists" in res.get_json()["error"]


# A-09: White box, password stored as a hash (NFR-04)
def test_password_is_stored_hashed_not_plain_text(client):
    register(client, password="password123")
    customer = Customer.query.filter_by(email="ada@example.com").first()
    assert customer.password_hash != "password123"
    assert "password123" not in customer.password_hash


# A-15: Equivalence class, whitespace-only input
def test_register_with_blank_name_is_rejected(client):
    assert register(client, name="   ").status_code == 400


# --- Logging in ---

# A-10: Equivalence class, valid input
def test_login_with_correct_details_returns_token(client):
    register(client)
    res = login(client)
    assert res.status_code == 200
    assert res.get_json()["token"]


# A-11: Equivalence class, wrong password
def test_login_with_wrong_password_is_rejected(client):
    register(client)
    assert login(client, password="wrongpassword").status_code == 401


# A-12: Equivalence class, unknown email; same message as a wrong password
def test_unknown_email_gives_same_message_as_wrong_password(client):
    register(client)
    wrong_password = login(client, password="wrongpassword")
    unknown_email = login(client, email="nobody@example.com")
    assert unknown_email.status_code == 401
    assert unknown_email.get_json()["error"] == wrong_password.get_json()["error"]


# --- Who is logged in (/me) ---

# A-13: Equivalence class, authenticated (uses Sam's register fixture)
def test_me_with_token_returns_profile(client, register):
    res = client.get("/api/auth/me", headers=register("Ada"))
    assert res.status_code == 200
    profile = res.get_json()
    assert profile["email"] == "ada@example.com"
    assert "password" not in profile
    assert "passwordHash" not in profile


# A-14: Equivalence class, unauthenticated
def test_me_without_token_is_rejected(client):
    assert client.get("/api/auth/me").status_code == 401