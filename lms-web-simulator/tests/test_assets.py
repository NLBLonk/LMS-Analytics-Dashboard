"""Check that the HTML shell references files shipped in the checkout."""
from html.parser import HTMLParser

import app


class Assets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "link", "img"):
            values = dict(attrs)
            url = values.get("src") or values.get("href", "")
            if url.startswith("/static/"):
                self.urls.add(url)


def test_local_assets_load(monkeypatch):
    monkeypatch.setattr(app.c, "PASSWORD", "")
    with app.app.test_client() as client:
        page = client.get("/")
        assert page.status_code == 200
        parser = Assets()
        parser.feed(page.get_data(as_text=True))
        assert any(url.endswith(".css") for url in parser.urls)
        assert any(url.endswith(".js") for url in parser.urls)
        for url in sorted(parser.urls):
            with client.get(url) as response:
                assert response.status_code == 200, url
                assert response.mimetype != "text/html", url
                assert response.get_data(), url
