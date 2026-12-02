def test_app_uses_throwaway_database(app):
    assert app.config["SQLALCHEMY_DATABASE_URI"] == "sqlite://"


def test_home_lists_seeded_books(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Demo Book One" in response.data
    