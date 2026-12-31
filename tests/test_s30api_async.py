"""Tests the s30api_async methods not covered by other tests"""
# pylint: disable=line-too-long
# pylint: disable=protected-access
# pylint: disable=protected-access
# pylint: disable=missing-function-docstring
# pylint: disable=invalid-name

import logging
import re
import ssl
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from aiohttp import ClientSession
from lennoxs30api.s30api_async import (
    APPLICATION_ID,
    APPLICATION_ID_LAN,
    APPLICATION_ID_V2,
    CLOUD_API_PROFILES,
    LennoxCloudApiVersion,
    V1_PROFILE,
    V2_PROFILE,
    s30api_async,
)
from lennoxs30api.s30exception import S30Exception, EC_BAD_PARAMETERS, EC_COMMS_ERROR


def test_seturl_protocol(api: s30api_async):
    api._protocol = "https"
    assert api.set_url_protocol("https://myurl.com") == "https://myurl.com"
    api._protocol = "http"
    assert api.set_url_protocol("https://myurl.com") == "http://myurl.com"


def test_getClientId(api: s30api_async):
    api.isLANConnection = True
    assert api.getClientId() == api._applicationid
    api.isLANConnection = False
    assert api.getClientId() == f"{api._applicationid}_{api._username}"


@pytest.mark.asyncio
async def test_shutdown(api: s30api_async):
    with patch.object(api, "logout") as mock_logout, patch.object(api, "_close_session") as mock_close_session:
        api.isLANConnection = False
        api.loginBearerToken = None
        await api.shutdown()
        mock_logout.assert_not_called()
        mock_close_session.assert_called_once()

    with patch.object(api, "logout") as mock_logout, patch.object(api, "_close_session") as mock_close_session:
        api.isLANConnection = True
        api.loginBearerToken = None
        api._create_session()
        await api.shutdown()
        mock_logout.assert_called_once()
        mock_close_session.assert_called_once()

    with patch.object(api, "logout") as mock_logout, patch.object(api, "_close_session") as mock_close_session:
        api.isLANConnection = False
        api.loginBearerToken = "ABC"
        await api.shutdown()
        mock_logout.assert_called_once()
        mock_close_session.assert_called_once()


class FakeSession(object):
    """Helper to mock closing sessions"""

    def __init__(self, raise_exception=False):
        self.call_count = 0
        self.raise_exception = raise_exception

    async def close(self):
        if self.raise_exception is True:
            raise ValueError("bad value")
        self.call_count += 1


@pytest.mark.asyncio
async def test_close_session(api: s30api_async, caplog):
    api._session = None
    await api._close_session()

    session = FakeSession()
    api._session = session
    await api._close_session()
    assert session.call_count == 1
    assert api._session is None

    with caplog.at_level(logging.ERROR):
        caplog.clear()
        session = FakeSession(True)
        api._session = session
        await api._close_session()
        assert api._session is None
        assert len(caplog.messages) == 1
        assert "close_session" in caplog.messages[0]
        assert "bad value" in caplog.messages[0]


@pytest.mark.asyncio
async def test_no_session_raises_s30exception(api: s30api_async, caplog):
    api._session = None
    with pytest.raises(S30Exception) as exc:
        await api.get("http://x", headers={}, params={})
    assert exc.value.error_code == EC_COMMS_ERROR
    with pytest.raises(S30Exception) as exc:
        await api.post("http://x", headers={}, data="a")
    assert exc.value.error_code == EC_COMMS_ERROR
    with pytest.raises(S30Exception) as exc:
        await api.messagePump()
    assert exc.value.error_code == EC_COMMS_ERROR
    assert "unexpected exception" not in caplog.text


@pytest.mark.asyncio
async def test_create_session(api: s30api_async):
    api._session = None
    assert api.timeout == 300
    api._create_session()
    assert api._session is not None
    assert api._session.timeout.total == 300


@pytest.mark.asyncio
async def test_caller_session_is_reused_and_never_closed():
    async with ClientSession() as session:
        api = s30api_async.local("thermostat.local", session=session)
        with patch.object(api, "logout") as mock_logout:
            # Never connected, so there is nothing to log out of
            await api.shutdown()
            mock_logout.assert_not_called()

        with patch.object(api, "login"):
            await api.serverConnect()
            await api.serverConnect()
        assert api._session is session

        with patch.object(api, "logout") as mock_logout:
            await api.shutdown()
            mock_logout.assert_called_once()
        assert api._session is None
        assert not session.closed

    api._create_session()
    with pytest.raises(S30Exception) as exc:
        await api.post("https://thermostat.local")
    assert exc.value.error_code == EC_COMMS_ERROR


@pytest.mark.asyncio
async def test_caller_session_settings_are_overridden():
    session = MagicMock(closed=False)
    session.post = AsyncMock(return_value=MagicMock(status=200))
    session.get = AsyncMock(return_value=MagicMock(status=200))
    api = s30api_async.cloud("user", "password", cloud_api_version="v1", timeout=42, session=session)
    api._create_session()

    await api.post("https://example.com")
    await api.get("https://example.com")

    for call in (session.post.call_args, session.get.call_args):
        assert call.kwargs["timeout"].total == 42
        assert call.kwargs["raise_for_status"] is False
        # ssl=True would let a session that does not verify certificates send the password unverified
        assert call.kwargs["ssl"].verify_mode == ssl.CERT_REQUIRED
        assert call.kwargs["ssl"].check_hostname is True


@pytest.mark.asyncio
async def test_server_connect(api: s30api_async):
    with (
        patch.object(api, "_close_session") as mock_close_session,
        patch.object(api, "_create_session") as mock_create_session,
        patch.object(api, "authenticate") as mock_authenticate,
        patch.object(api, "login") as mock_login,
        patch.object(api, "negotiate") as mock_negotiate,
    ):
        api.metrics.last_reconnect_time = None
        await api.serverConnect()
        mock_close_session.assert_called_once()
        mock_create_session.assert_called_once()
        mock_authenticate.assert_called_once()
        mock_login.assert_called_once()
        mock_negotiate.assert_called_once()
        assert api.metrics.last_reconnect_time is not None


def test_homes(api: s30api_async):
    home = api.getOrCreateHome(1234567)
    home1 = api.getHomeByIdx(0)
    assert home is home1
    assert api.getHomeByIdx(1) is None

    home_list = api.getHomes()
    assert home_list[0] is home


class MockResponse(object):
    """Mock Response"""

    def __init__(self, return_value: int):
        self.status: int = return_value


@pytest.mark.asyncio
async def test_post(api: s30api_async):
    api._create_session()
    with patch.object(api._session, "post", new=AsyncMock()) as mock_post:
        api.isLANConnection = False
        api.metrics.reset()
        api.ssl = True
        mock_response = MockResponse(200)
        mock_post.return_value = mock_response
        response = await api.post("www.google.com", headers="headers", data="test")
        assert response is mock_response
        call = mock_post.mock_calls[0]
        assert call.args[0] == "www.google.com"
        assert call.kwargs["headers"] == "headers"
        assert call.kwargs["data"] == "test"
        assert call.kwargs["ssl"] is True

        assert api.metrics.bytes_out == 4
        assert api.metrics.send_count == 1
        assert api.metrics.receive_count == 1
        assert api.metrics.http_2xx_cnt == 1

    with patch.object(api._session, "post", new=AsyncMock()) as mock_post:
        api.isLANConnection = True
        api.metrics.reset()
        api.ssl = False
        mock_response = MockResponse(400)
        mock_post.return_value = mock_response
        response = await api.post("www.google.com", headers="headers", data="test")
        assert response is mock_response
        call = mock_post.mock_calls[0]
        assert call.args[0] == "www.google.com"
        assert call.kwargs["headers"] is None
        assert call.kwargs["data"] == "test"
        assert call.kwargs["ssl"] is False

        assert api.metrics.bytes_out == 4
        assert api.metrics.send_count == 1
        assert api.metrics.receive_count == 1
        assert api.metrics.http_2xx_cnt == 0
        assert api.metrics.http_4xx_cnt == 1
        assert api.metrics.error_count == 1

    with patch.object(api._session, "post", new=AsyncMock()) as mock_post:
        api.isLANConnection = True
        api.metrics.reset()
        api.ssl = False
        mock_response = MockResponse(200)
        mock_post.return_value = mock_response
        response = await api.post("www.google.com", headers="headers")
        assert response is mock_response
        call = mock_post.mock_calls[0]
        assert call.args[0] == "www.google.com"
        assert call.kwargs["headers"] is None
        assert call.kwargs["data"] is None
        assert call.kwargs["ssl"] is False

        assert api.metrics.send_count == 0
        assert api.metrics.bytes_out == 0
        assert api.metrics.receive_count == 1
        assert api.metrics.http_2xx_cnt == 1


@pytest.mark.asyncio
async def test_get(api: s30api_async):
    api._create_session()
    with patch.object(api._session, "get", new=AsyncMock()) as mock_get:
        api.isLANConnection = False
        api.metrics.reset()
        api.ssl = True
        mock_response = MockResponse(200)
        mock_get.return_value = mock_response
        response = await api.get("www.google.com", headers="headers")
        assert response is mock_response
        call = mock_get.mock_calls[0]
        assert call.args[0] == "www.google.com"
        assert call.kwargs["headers"] == "headers"
        assert call.kwargs["ssl"] is True

        assert api.metrics.receive_count == 1
        assert api.metrics.http_2xx_cnt == 1

    with patch.object(api._session, "get", new=AsyncMock()) as mock_get:
        api.isLANConnection = True
        api.metrics.reset()
        api.ssl = False
        mock_response = MockResponse(400)
        mock_get.return_value = mock_response
        response = await api.get("www.google.com", headers="headers")
        assert response is mock_response
        call = mock_get.mock_calls[0]
        assert call.args[0] == "www.google.com"
        assert call.kwargs["headers"] is None
        assert call.kwargs["ssl"] is False

        assert api.metrics.receive_count == 1
        assert api.metrics.http_2xx_cnt == 0
        assert api.metrics.http_4xx_cnt == 1
        assert api.metrics.error_count == 1


@pytest.mark.parametrize(
    "ip_address, version, expected",
    [
        (None, "v1", APPLICATION_ID),
        (None, "v2", APPLICATION_ID_V2),
        ("10.0.0.1", "v1", APPLICATION_ID_LAN),
        ("10.0.0.1", "v2", APPLICATION_ID_LAN),
    ],
)
def test_default_app_id_is_stable_per_connection_type(ip_address, version, expected):
    def make(app_id):
        return s30api_async(username="u", password="p", app_id=app_id, ip_address=ip_address, cloud_api_version=version)

    assert make(None)._applicationid == expected
    assert make(None)._applicationid == expected
    assert make("mine")._applicationid == "mine"


def test_generate_v2_app_id():
    app_ids = {s30api_async.generate_v2_app_id() for _ in range(20)}
    assert len(app_ids) == 20
    for app_id in app_ids:
        assert re.fullmatch(r"mapp0\d{18}", app_id)
        assert len(app_id) == len(APPLICATION_ID_V2)


def test_generate_v2_app_id_keeps_leading_zeros():
    with patch("random.randrange", return_value=7):
        assert s30api_async.generate_v2_app_id() == "mapp0000000000000000007"


@pytest.mark.parametrize(
    "app_id, expected",
    [
        (APPLICATION_ID, LennoxCloudApiVersion.V1),
        ("mapp079372367620210714081037", LennoxCloudApiVersion.V1),
        (APPLICATION_ID_V2, LennoxCloudApiVersion.V2),
        ("mapp0645234745347963780", LennoxCloudApiVersion.V2),
        ("mapp29962497845214533", None),
        ("mapp0123", None),
        ("mapp0061224551791522029x", None),
        ("myapp_id", None),
        (APPLICATION_ID_LAN, None),
    ],
)
def test_identify_app_id(app_id, expected):
    assert s30api_async.identify_app_id(app_id) is expected


def test_unknown_cloud_api_version_is_rejected():
    with pytest.raises(ValueError):
        s30api_async(username="u", password="p", app_id="app", ip_address=None, cloud_api_version="v3")


@pytest.mark.parametrize("version", [None, "v1", "v2", "v3"])
def test_local_connection_needs_only_ip_address_and_has_no_cloud_api_version(version):
    api = s30api_async(ip_address="10.0.0.1", cloud_api_version=version)
    assert api.cloud_api_version is None
    assert api.url_login == f"https://10.0.0.1/Endpoints/{APPLICATION_ID_LAN}/Connect"


def test_cloud_api_version_none_means_v1():
    api = s30api_async("u", "p", cloud_api_version=None)
    assert api.cloud_api_version is LennoxCloudApiVersion.V1
    assert api._applicationid == APPLICATION_ID


def test_local_connection_setup():
    api = s30api_async(ip_address="10.0.0.1", protocol="http")
    assert api.isLANConnection is True
    assert api.ip == "10.0.0.1"
    assert api.url_retrieve == f"http://10.0.0.1/Messages/{APPLICATION_ID_LAN}/Retrieve"
    # The thermostat's certificate is self issued, so it cannot be verified
    assert api.ssl.verify_mode == ssl.CERT_NONE


def test_cloud_connection_verifies_certificates():
    api = s30api_async("u", "p")
    assert api.isLANConnection is False
    assert api.ssl is True


def test_local_factory_passes_every_argument(tmp_path):
    log_file = str(tmp_path / "messages.log")
    api = s30api_async.local(
        "10.0.0.1",
        app_id="mine",
        protocol="http",
        long_poll_delay=7,
        timeout=9,
        pii_message_logs=True,
        message_debug_logging=False,
        message_logging_file=log_file,
    )
    assert api.isLANConnection is True
    assert api.url_retrieve == "http://10.0.0.1/Messages/mine/Retrieve"
    assert (api.long_poll_delay, api.timeout, api._pii_message_logs) == (7, 9, True)
    assert api.message_log.enabled is False
    assert api.message_log.logger_name.endswith(log_file)


def test_cloud_factory_passes_every_argument(tmp_path):
    log_file = str(tmp_path / "messages.log")
    api = s30api_async.cloud(
        "u",
        "p",
        cloud_api_version="v2",
        app_id="mine",
        long_poll_delay=7,
        timeout=9,
        pii_message_logs=True,
        message_debug_logging=False,
        message_logging_file=log_file,
    )
    assert api.isLANConnection is False
    assert api.cloud_api_version is LennoxCloudApiVersion.V2
    assert (api._username, api._password, api._applicationid) == ("u", "p", "mine")
    assert (api.long_poll_delay, api.timeout, api._pii_message_logs) == (7, 9, True)
    assert api.message_log.enabled is False
    assert api.message_log.logger_name.endswith(log_file)


@pytest.mark.parametrize("ip_address", [None, ""])
def test_local_factory_requires_ip_address(ip_address):
    with pytest.raises(S30Exception) as exc:
        s30api_async.local(ip_address)
    assert exc.value.error_code == EC_BAD_PARAMETERS


@pytest.mark.parametrize(
    "username, password, version",
    [(None, "p", "v2"), ("", "p", "v2"), ("u", None, "v2"), ("u", "", "v2"), ("u", "p", None)],
)
def test_cloud_factory_rejects_missing_values(username, password, version):
    with pytest.raises(S30Exception) as exc:
        s30api_async.cloud(username, password, cloud_api_version=version)
    assert exc.value.error_code == EC_BAD_PARAMETERS


def test_cloud_urls_follow_selected_version():
    legacy = s30api_async(username="u", password="p", app_id="app", ip_address=None)
    assert legacy.url_retrieve == CLOUD_API_PROFILES[LennoxCloudApiVersion.V1].url_retrieve
    assert legacy.url_retrieve.startswith("https://icretrieveapi.myicomfort.com/")
    prod4 = s30api_async(username="u", password="p", app_id="app", ip_address=None, cloud_api_version="v2")
    assert prod4.url_retrieve == V2_PROFILE.url_retrieve
    assert prod4.url_retrieve.startswith("https://retrieveapimobile.prod4.myicomfort.com/")
    assert prod4.url_negotiate is None


@pytest.mark.asyncio
async def test_negotiate_skipped_for_v2():
    api = s30api_async(username="u", password="p", app_id="app", ip_address=None, cloud_api_version="v2")
    with patch.object(api, "get") as mock_get:
        await api.negotiate()
        mock_get.assert_not_called()


class _FakeResponse:
    """Minimal aiohttp response stand-in"""

    def __init__(self, status=200, text="", json_body=None):
        self.status = status
        self.content_length = 0
        self._text = text
        self._json = json_body

    async def text(self):
        return self._text

    async def json(self):
        return self._json


def _prod4_api() -> s30api_async:
    api = s30api_async(username="u", password="p", app_id="app", ip_address=None, cloud_api_version="v2")
    api.loginBearerToken = "bearer"
    return api


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "version, expected_url, expected_params, expect_prod4_headers",
    [
        (
            "v1",
            "https://icretrieveapi.myicomfort.com/v1/messages/retrieve",
            {"Direction": "Oldest-to-Newest", "MessageCount": "10", "StartTime": "1", "LongPollingTimeout": "0"},
            False,
        ),
        (
            "v2",
            "https://retrieveapimobile.prod4.myicomfort.com/v1/messages/retrieve",
            {"direction": "Oldest-to-Newest", "messageCount": "10", "startTime": "1", "LongPollingTimeout": "15"},
            True,
        ),
    ],
)
async def test_retrieve_params_and_headers_by_version(version, expected_url, expected_params, expect_prod4_headers):
    api = s30api_async(username="u", password="p", app_id="app", ip_address=None, cloud_api_version=version)
    api.loginBearerToken = "bearer"
    with patch.object(api, "get", new=AsyncMock(return_value=_FakeResponse(text='{"messages": []}'))) as mock_get:
        await api.messagePump()
    assert mock_get.call_args.args[0] == expected_url
    assert mock_get.call_args.kwargs["params"] == expected_params
    headers = mock_get.call_args.kwargs["headers"]
    assert ("app-version" in headers) is expect_prod4_headers


@pytest.mark.asyncio
async def test_prod4_authenticate_endpoint():
    api = _prod4_api()
    body = {"serverAssigned": {"security": {"certificateToken": {"encoded": "tok"}}}}
    with patch.object(api, "post", new=AsyncMock(return_value=_FakeResponse(json_body=body))) as mock_post:
        await api.authenticate()
    assert mock_post.call_args.args[0] == "https://gatewaymobile.prod4.myicomfort.com/v1/mobile/authenticate"
    assert api.authBearerToken == "tok"


@pytest.mark.asyncio
async def test_prod4_login_endpoint_and_body():
    api = _prod4_api()
    with (
        patch.object(api, "post", new=AsyncMock(return_value=_FakeResponse(json_body={}))) as mock_post,
        patch.object(api, "process_login_response"),
    ):
        await api.login()
    assert mock_post.call_args.args[0] == "https://gatewaymobile.prod4.myicomfort.com/v2/user/login"
    body = mock_post.call_args.kwargs["data"]
    assert "username=u" in body and "applicationid=app" in body and "grant_type=password" in body
    assert mock_post.call_args.kwargs["headers"]["app-version"] == "4.75.0033"


@pytest.mark.asyncio
async def test_prod4_requestdata_endpoint_and_casing():
    api = _prod4_api()
    with patch.object(api, "post", new=AsyncMock(return_value=_FakeResponse(json_body={"code": 1}))) as mock_post:
        await api.requestDataHelper("sys-1", '"AdditionalParameters":{"JSONPath":"1;/system"}')
    assert mock_post.call_args.args[0] == "https://requestdataapimobile.prod4.myicomfort.com/v1/messages/requestData"
    assert '"MessageType":"RequestData"' in mock_post.call_args.kwargs["data"]
    assert mock_post.call_args.kwargs["headers"]["device"] == "tablet"


PROD4_POST_HEADERS = {
    "Authorization": "bearer",
    "Content-Type": "application/json",
    "app-gen-supported": "u-app",
    "app-os": "ios",
    "app-os-version": "26.6.1",
    "app-version": "4.75.0033",
    "device": "tablet",
    "request-channel": "mobileapp",
    "user-agent": "lx_ic3_mobile_appstore/4.75.0033 (iPad; iOS 26.6.1; Scale/2.00)",
    "accept": "*/*",
    "accept-language": "en-US;q=1",
    "accept-encoding": "gzip, deflate",
}


@pytest.mark.asyncio
async def test_prod4_publish_endpoint():
    api = _prod4_api()
    with patch.object(api, "post", new=AsyncMock(return_value=_FakeResponse(text='{"code":1,"message":"ok"}'))) as mock_post:
        await api.publishMessageHelper("sys-1", '"Data":{}')
    assert mock_post.call_args.args[0] == "https://publishapimobile.prod4.myicomfort.com/v1/messages/publish"
    assert mock_post.call_args.kwargs["headers"] == PROD4_POST_HEADERS


@pytest.mark.asyncio
async def test_prod4_logout_endpoint():
    api = _prod4_api()
    with patch.object(api, "post", new=AsyncMock(return_value=_FakeResponse(status=200))) as mock_post:
        await api.logout()
    assert mock_post.call_args.args[0] == "https://gatewaymobile.prod4.myicomfort.com/v1/user/logout"
    assert mock_post.call_args.kwargs["headers"] == PROD4_POST_HEADERS
    assert mock_post.call_args.kwargs["data"] is None
