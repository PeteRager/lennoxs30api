"""Test Login"""

# pylint: disable=line-too-long
import json
import logging
from unittest.mock import patch
from urllib.parse import parse_qs

import aiohttp
import pytest

from lennoxs30api.s30api_async import (
    CLOUD_LOGIN_URL,
    USER_AGENT,
    LennoxCloudApiVersion,
    s30api_async,
)
from lennoxs30api.s30exception import (
    EC_COMMS_ERROR,
    EC_LOGIN,
    S30Exception,
)
from tests.conftest import loadfile


class GoodResponse:
    """Mocks a good response"""

    def __init__(self, status=200, app_id="app_id", code=1):
        self.status_code = status
        self.app_id = app_id
        self.code = code

    @property
    def status(self) -> int:
        """ "Http status"""
        return self.status_code

    async def json(self):
        """JSON response"""
        return loadfile("login_response.json")

    async def text(self):
        """Text"""
        return '{"code":' + str(self.code) + ',"message":"RequestData: success [' + self.app_id + ']"}'


@pytest.mark.asyncio
async def test_login_local_200():
    """Test login local with http 200 response"""
    api: s30api_async = s30api_async(username=None, password=None, app_id="myapp_id", ip_address="10.0.0.1")
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(app_id="myapp_id")
        await api.login()
        assert mock_post.call_count == 1
        url = mock_post.call_args_list[0][0][0]
        assert url == api.url_login
        assert "myapp_id" in url


@pytest.mark.asyncio
async def test_login_local_204():
    """Test http 204 response"""
    api: s30api_async = s30api_async(username=None, password=None, app_id="myapp_id", ip_address="10.0.0.1")
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(status=204, app_id="myapp_id")
        await api.login()
        assert mock_post.call_count == 1
        url = mock_post.call_args_list[0][0][0]
        assert url == api.url_login
        assert "myapp_id" in url


@pytest.mark.asyncio
async def test_login_local_400():
    """Tests http 400 response"""
    api: s30api_async = s30api_async(username=None, password=None, app_id="myapp_id", ip_address="10.0.0.1")
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(status=400, app_id="myapp_id")
        with pytest.raises(S30Exception) as exc:
            await api.login()
        ex = exc.value
        assert ex.error_code == EC_LOGIN
        assert "400" in ex.message
        assert "login" in ex.message
        assert api.url_login in ex.message


@pytest.mark.asyncio
async def test_login_client_response_error(api: s30api_async, caplog):
    """Test aiohttp client response error"""
    with patch.object(api, "post") as mock_post:
        mock_post.side_effect = aiohttp.ClientResponseError(
            status=400,
            request_info="myurl",
            headers={"header_1": "1", "header_2": "2"},
            message="unexpected content-length header",
            history={},
        )
        with pytest.raises(S30Exception) as exc:
            await api.login()
        e = exc.value
        assert e.error_code == EC_COMMS_ERROR
        assert "unexpected content-length header" in e.message

    with patch.object(api, "post") as mock_post:
        mock_post.side_effect = aiohttp.ClientResponseError(
            status=400,
            request_info="myurl",
            headers={"header_1": "1", "header_2": "2"},
            message="some other error",
            history={},
        )
        with caplog.at_level(logging.ERROR):
            caplog.clear()
            with pytest.raises(S30Exception) as exc:
                await api.login()
            e: S30Exception = exc.value
            assert e.error_code == EC_COMMS_ERROR
            assert "some other error" in e.message
            assert len(caplog.records) == 0

    with patch.object(api, "post") as mock_post:
        mock_post.side_effect = aiohttp.ServerDisconnectedError()
        with caplog.at_level(logging.ERROR):
            assert api.metrics.last_error_time is not None
            caplog.clear()
            with pytest.raises(S30Exception) as exc:
                await api.login()
            e: S30Exception = exc.value
            assert e.error_code == EC_COMMS_ERROR
            assert "Server Disconnected" in e.message
            assert len(caplog.records) == 0


@pytest.mark.asyncio
async def test_login_cloud_200():
    """Test cloud login process with http 200 return"""
    api: s30api_async = s30api_async(
        username="pete@rager.com",
        password="password",
        app_id="myapp_id",
        ip_address=None,
    )
    api.authBearerToken = "Bearer certificate-token"
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(app_id="myapp_id")
        await api.login()
        assert mock_post.call_count == 1
        args, kwargs = mock_post.call_args_list[0]
        assert args == (CLOUD_LOGIN_URL,)
        assert api.url_login == "https://ic3messaging.myicomfort.com/v2/user/login"
        assert kwargs == {
            "headers": {
                "Authorization": "Bearer certificate-token",
                "Content-Type": "text/plain",
                "User-Agent": USER_AGENT,
            },
            "data": "username=pete@rager.com&password=password&grant_type=password&applicationid=myapp_id",
        }


BURP_LOGIN_URL = "https://gatewaymobile.prod4.myicomfort.com/v2/user/login"
BURP_LOGIN_HEADERS = {
    "Accept": "*/*",
    "App-Version": "4.75.0033",
    "Request-Channel": "mobileapp",
    "App-Os": "ios",
    "App-Gen-Supported": "u-app",
    "Accept-Language": "en-US;q=1",
    "Accept-Encoding": "gzip, deflate, br",
    "Content-Type": "application/x-www-form-urlencoded",
    "User-Agent": "lx_ic3_mobile_appstore/4.75.0033 (iPad; iOS 26.6.1; Scale/2.00)",
    "Device": "tablet",
    "App-Os-Version": "26.6.1",
}


@pytest.mark.asyncio
async def test_login_cloud_v2_matches_app_capture():
    """V2 (prod4) login sends the same URL, headers and form body as the Burp capture of the app"""
    api: s30api_async = s30api_async(
        username="user@example.com",
        password="p@ss&word",
        app_id="mapp0645234745347963780",
        ip_address=None,
        cloud_api_version=LennoxCloudApiVersion.V2,
    )
    api.authBearerToken = "Bearer certificate-token"
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(app_id="mapp0645234745347963780")
        await api.login()
    args, kwargs = mock_post.call_args_list[0]
    assert args == (BURP_LOGIN_URL,)

    # Compare header names case-insensitively, and reject the same name being sent twice
    sent_names = [k.lower() for k in kwargs["headers"]]
    assert len(sent_names) == len(set(sent_names))
    expected = {k.lower(): v for k, v in BURP_LOGIN_HEADERS.items()}
    expected["authorization"] = "Bearer certificate-token"
    assert {k.lower(): v for k, v in kwargs["headers"].items()} == expected

    assert parse_qs(kwargs["data"], keep_blank_values=True) == {
        "username": ["user@example.com"],
        "password": ["p@ss&word"],
        "grant_type": ["password"],
        "applicationid": ["mapp0645234745347963780"],
    }


@pytest.mark.asyncio
async def test_login_cloud_400():
    """Test cloud login 400 response"""
    api: s30api_async = s30api_async(
        username="pete@rager.com",
        password="password",
        app_id="myapp_id",
        ip_address=None,
    )
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = GoodResponse(status=400, app_id="myapp_id")
        with pytest.raises(S30Exception) as exc:
            await api.login()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_LOGIN
        assert "400" in ex.message
        assert "login" in ex.message
        assert api.url_login in ex.message


class BadJSONResponse:
    """Mock a bad response"""

    def __init__(self, status=200, app_id="app_id", code=1):
        self.status_code = status
        self.app_id = app_id
        self.code = code

    @property
    def status(self) -> int:
        """http status"""
        return self.status_code

    async def json(self):
        """Json body"""
        x = "this:::isnot_json"
        return json.loads(x)

    async def text(self):
        """Text body"""
        return '{"code":' + str(self.code) + ',"message":"RequestData: success [' + self.app_id + ']"}'


@pytest.mark.asyncio
async def test_login_bad_json():
    """Test login with bad json response"""
    api: s30api_async = s30api_async(
        username="pete@rager.com",
        password="password",
        app_id="myapp_id",
        ip_address=None,
    )
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = BadJSONResponse(status=200, app_id="myapp_id")
        with pytest.raises(S30Exception) as exc:
            await api.login()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_LOGIN
        assert "JSONDecodeError" in ex.message
        assert "login" in ex.message


class BadJSONKeyResponse:
    """Mock response with bad json"""

    def __init__(self, status=200, app_id="app_id", code=1):
        self.status_code = status
        self.app_id = app_id
        self.code = code

    @property
    def status(self) -> int:
        """http status"""
        return self.status_code

    async def json(self):
        """json response body"""
        x = loadfile("login_response.json")
        x["ServerAssignedRoot"] = "foobar"
        return x

    async def text(self):
        """text body"""
        return '{"code":' + str(self.code) + ',"message":"RequestData: success [' + self.app_id + ']"}'


@pytest.mark.asyncio
async def test_login_bad_missing_key():
    """Test login response with a missing key"""
    api: s30api_async = s30api_async(
        username="pete@rager.com",
        password="password",
        app_id="myapp_id",
        ip_address=None,
    )
    with patch.object(api, "post") as mock_post:
        mock_post.return_value = BadJSONKeyResponse(status=200, app_id="myapp_id")
        with pytest.raises(S30Exception) as exc:
            await api.login()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_LOGIN
        assert "login" in ex.message
