import pytest
import storage


def test_preview_never_falls_back_to_production(monkeypatch):
    monkeypatch.setenv('VERCEL_ENV', 'preview')
    monkeypatch.delenv('HORARY_PREVIEW_DATABASE_URL', raising=False)
    for key in ('HORARY_DATABASE_URL', 'DATABASE_URL', 'POSTGRES_URL'):
        monkeypatch.setenv(key, 'production-sentinel')
    assert storage.database_url() is None
    with pytest.raises(RuntimeError, match='Database is not configured'):
        storage.connect()
    monkeypatch.setenv('HORARY_PREVIEW_DATABASE_URL', 'preview-sentinel')
    assert storage.database_url() == 'preview-sentinel'


def test_production_does_not_use_preview_database(monkeypatch):
    monkeypatch.setenv('VERCEL_ENV', 'production')
    monkeypatch.setenv('HORARY_PREVIEW_DATABASE_URL', 'preview-sentinel')
    monkeypatch.setenv('HORARY_DATABASE_URL', 'production-sentinel')
    assert storage.database_url() == 'production-sentinel'
