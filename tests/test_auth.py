import pytest

from app import create_app, db
from app.models import User
from config import Config


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    MAIL_SUPPRESS_SEND = True
    SECRET_KEY = "test-secret"


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register(client, username="alice", email="alice@example.com", password="strongpass1"):
    return client.post(
        "/auth/register",
        data={"username": username, "email": email, "password": password, "confirm": password},
        follow_redirects=True,
    )


def login(client, email="alice@example.com", password="strongpass1"):
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def test_register_creates_user(client, app):
    response = register(client)
    assert response.status_code == 200
    with app.app_context():
        user = User.query.filter_by(email="alice@example.com").first()
        assert user is not None
        assert user.username == "alice"
        assert user.password_hash != "strongpass1"


def test_login_with_correct_credentials(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    assert b"Your notes" in response.data or b"New note" in response.data


def test_login_with_wrong_password(client):
    register(client)
    response = client.post(
        "/auth/login",
        data={"email": "alice@example.com", "password": "wrong"},
        follow_redirects=True,
    )
    assert b"Invalid email or password" in response.data


def test_notes_require_login(client):
    response = client.get("/notes/", follow_redirects=False)
    assert response.status_code == 302
    assert "/auth/login" in response.headers["Location"]


def test_create_and_view_note(client):
    register(client)
    login(client)
    response = client.post(
        "/notes/",
        data={"body": "My first note"},
        follow_redirects=True,
    )
    assert b"My first note" in response.data


def test_users_cannot_see_each_others_notes(client, app):
    register(client, username="alice", email="alice@example.com")
    login(client)
    client.post("/notes/", data={"body": "Alice secret"}, follow_redirects=True)
    client.get("/auth/logout", follow_redirects=True)

    register(client, username="bob", email="bob@example.com", password="strongpass2")
    login(client, email="bob@example.com", password="strongpass2")
    response = client.get("/notes/")
    assert b"Alice secret" not in response.data


def test_password_reset_token_round_trip(app):
    with app.app_context():
        user = User(email="alice@example.com", username="alice")
        user.set_password("strongpass1")
        db.session.add(user)
        db.session.commit()

        token = user.get_reset_token()
        recovered = User.verify_reset_token(token)
        assert recovered is not None
        assert recovered.id == user.id


def test_invalid_reset_token_returns_none(app):
    with app.app_context():
        assert User.verify_reset_token("not-a-real-token") is None
