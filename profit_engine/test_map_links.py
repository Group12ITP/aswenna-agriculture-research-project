from contextlib import contextmanager

import httpx
import pytest
from fastapi import HTTPException

from profit_engine.map_links import MapLink, resolve_map_link


def test_resolver_reads_redirect_without_fetching_target(monkeypatch):
    calls = []
    destination = "https://www.google.com/maps/place/Farm/data=!3d6.88!4d80.92"

    @contextmanager
    def client(**options):
        assert options["follow_redirects"] is False

        def respond(request):
            calls.append(str(request.url))
            return httpx.Response(302, headers={"location": destination})

        with real_client(transport=httpx.MockTransport(respond), **options) as current:
            yield current

    real_client = httpx.Client
    monkeypatch.setattr(httpx, "Client", client)
    result = resolve_map_link(MapLink(url="https://maps.app.goo.gl/example?g_st=link"))
    assert calls == ["https://maps.app.goo.gl/example"]
    assert result == {"url": destination}


@pytest.mark.parametrize("url", ["http://maps.app.goo.gl/example", "https://maps.app.goo.gl.evil.test/example",
    "https://maps.app.goo.gl:444/example", "https://goo.gl/other/example"])
def test_resolver_rejects_other_endpoints(url):
    with pytest.raises(HTTPException) as failure:
        resolve_map_link(MapLink(url=url))
    assert failure.value.status_code == 400
