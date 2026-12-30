import pytest
import app


@pytest.mark.parametrize("raw", [b"{", b"[]", b'{"interval":0}', bytes([255])])
def test_bad_saved_settings_are_preserved(raw, monkeypatch, tmp_path):
    path = tmp_path / "settings.json"
    path.write_bytes(raw)
    monkeypatch.setattr(app, "settings_file", path)
    assert app.defaults() == app.DEFAULTS
    assert path.read_bytes() == raw
