import asyncio
import inspect
import json
import unittest
from http.server import SimpleHTTPRequestHandler
from urllib.parse import parse_qs

import pytest

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from slack_sdk.web.async_client import AsyncWebClient
from slack_sdk.web.legacy_client import LegacyWebClient
from tests.mock_web_api_server import cleanup_mock_web_api_server, setup_mock_web_api_server


class OAuthRequestHandler(SimpleHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")
        response = {
            "ok": True,
            "authorization": self.headers.get("Authorization"),
            "body": parse_qs(body),
            "path": self.path,
        }
        if self.path in ("/oauth.access", "/openid.connect.token"):
            if response["authorization"] != "Basic MTExLjIyMjpzZWNyZXQ=":
                response.update({"ok": False, "error": "invalid_client_secret"})
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode("utf-8"))


class ApiCallOverride:
    def api_call(
        self,
        api_method,
        *,
        http_verb="POST",
        files=None,
        data=None,
        params=None,
        json=None,
        headers=None,
        auth=None,
    ):
        return super().api_call(
            api_method,
            http_verb=http_verb,
            files=files,
            data=data,
            params=params,
            json=json,
            headers=headers,
            auth=auth,
        )


class WrappedWebClient(ApiCallOverride, WebClient):
    pass


class WrappedLegacyWebClient(ApiCallOverride, LegacyWebClient):
    pass


class WrappedAsyncWebClient(AsyncWebClient):
    async def api_call(
        self,
        api_method,
        *,
        http_verb="POST",
        files=None,
        data=None,
        params=None,
        json=None,
        headers=None,
        auth=None,
    ):
        return await super().api_call(
            api_method,
            http_verb=http_verb,
            files=files,
            data=data,
            params=params,
            json=json,
            headers=headers,
            auth=auth,
        )


@pytest.fixture(params=["sync", "async", "legacy", "legacy_aiohttp", "legacy_async"])
def oauth_client(request):
    server = unittest.TestCase()
    setup_mock_web_api_server(server, OAuthRequestHandler)
    loop = asyncio.new_event_loop()
    args = {"token": "xoxb-stale-example", "base_url": server.thread.server_url}
    try:
        if request.param == "sync":
            client = WrappedWebClient(**args)
        elif request.param == "async":
            client = WrappedAsyncWebClient(**args)
        else:
            client = WrappedLegacyWebClient(
                **args,
                loop=loop,
                use_sync_aiohttp=request.param == "legacy_aiohttp",
                run_async=request.param == "legacy_async",
            )
        yield client, loop
    finally:
        loop.run_until_complete(loop.shutdown_asyncgens())
        loop.close()
        cleanup_mock_web_api_server(server)


@pytest.mark.parametrize("method", ["oauth_v2_access", "oauth_v2_user_access", "oauth_access", "openid_connect_token"])
def test_oauth_with_existing_api_call_override(oauth_client, method):
    client, loop = oauth_client

    def resolve(response):
        return loop.run_until_complete(response) if inspect.isawaitable(response) else response

    args = {"client_id": "111.222", "code": "codeeeeeeeeee"}
    expected_body = {"code": ["codeeeeeeeeee"]}
    expected_auth = "Basic MTExLjIyMjpzZWNyZXQ="
    if method in ("oauth_v2_access", "oauth_v2_user_access"):
        args["code_verifier"] = "secret12345"
        expected_body.update({"client_id": ["111.222"], "code_verifier": ["secret12345"]})
        expected_auth = None
    else:
        args["client_secret"] = "secret"

    response = resolve(getattr(client, method)(**args))
    assert response["authorization"] == expected_auth
    assert response["body"] == expected_body
    assert client.token == "xoxb-stale-example"

    if method == "oauth_v2_access":
        response = resolve(client.api_call("/oauth.v2.access", data=args.copy()))
        assert response["authorization"] is None
        for request in (
            {"params": {"token": "xoxb-explicit"}},
            {"json": {"token": "xoxb-explicit"}},
            {"headers": {"Authorization": "Bearer xoxb-explicit"}},
        ):
            response = resolve(client.api_call("oauth.v2.access", **request))
            assert response["authorization"] == "Bearer xoxb-explicit"
        response = resolve(client.oauth_v2_exchange(token="xoxb-explicit", client_id="111.222", client_secret="secret"))
        assert response["authorization"] == "Bearer xoxb-explicit"

    response = resolve(client.api_test())
    assert response["authorization"] == "Bearer xoxb-stale-example"
    assert client.token == "xoxb-stale-example"


@pytest.mark.parametrize("method", ["oauth_access", "openid_connect_token"])
def test_token_endpoint_basic_auth_errors_preserve_client_token(oauth_client, method):
    client, loop = oauth_client

    def resolve(response):
        return loop.run_until_complete(response) if inspect.isawaitable(response) else response

    with pytest.raises(SlackApiError) as raised:
        resolve(getattr(client, method)(client_id="111.222", client_secret="wrong-secret", code="codeeeeeeeeee"))
    response = raised.value.response
    assert response.status_code == 200
    assert response["error"] == "invalid_client_secret"
    assert response["authorization"].startswith("Basic ")
    assert "client_id" not in response["body"]
    assert "client_secret" not in response["body"]
    assert client.token == "xoxb-stale-example"
    assert resolve(client.api_test())["authorization"] == "Bearer xoxb-stale-example"

    args = {"client_id": "111.222", "client_secret": "secret"}
    if method == "oauth_access":
        args.update({"code": "codeeeeeeeeee", "redirect_uri": "https://example.com/callback"})
        expected_body = {"code": ["codeeeeeeeeee"], "redirect_uri": ["https://example.com/callback"]}
        expected_path = "/oauth.access"
    else:
        args.update({"grant_type": "refresh_token", "refresh_token": "test-refresh-token"})
        expected_body = {"grant_type": ["refresh_token"], "refresh_token": ["test-refresh-token"]}
        expected_path = "/openid.connect.token"
    response = resolve(getattr(client, method)(**args))
    assert response["ok"] is True
    assert response["authorization"] == "Basic MTExLjIyMjpzZWNyZXQ="
    assert response["body"] == expected_body
    assert response["path"] == expected_path
    assert client.token == "xoxb-stale-example"
