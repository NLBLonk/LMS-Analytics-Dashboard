import pytest
from config import port


@pytest.mark.parametrize("value", ["0", "-1", "65536", "", "abc", "1.5"])
def test_invalid_port(monkeypatch, value):
    monkeypatch.setenv("APP_PORT", value)
    with pytest.raises(ValueError, match="APP_PORT"):
        port("APP_PORT", 5000)


def test_database_port(monkeypatch):
    monkeypatch.delenv("DB_PORT", raising=False)
    assert port("DB_PORT", 3306) == 3306
    monkeypatch.setenv("DB_PORT", " 65535 ")
    assert port("DB_PORT", 3306) == 65535
