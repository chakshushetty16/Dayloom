from app.core.config import Settings


def test_settings_parse_cors_origins_and_prefix():
    settings = Settings(
        cors_origins="https://example.test, http://localhost:3000", api_v1_prefix="/v2"
    )

    assert settings.cors_origins == ["https://example.test", "http://localhost:3000"]
    assert settings.api_v1_prefix == "/v2"


def test_database_url_is_optional():
    settings = Settings(database_url=None)

    assert settings.database_url_value is None


def test_google_credentials_are_optional_at_startup():
    settings = Settings(_env_file=None)

    assert settings.google_client_id is None
    assert settings.google_client_secret is None


def test_settings_load_from_environment(monkeypatch):
    monkeypatch.setenv("APP_NAME", "Dayloom test")
    monkeypatch.setenv("CORS_ORIGINS", "https://journal.example")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Dayloom test"
    assert settings.cors_origins == ["https://journal.example"]
