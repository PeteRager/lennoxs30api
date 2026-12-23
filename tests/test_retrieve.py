"""Tests the retrieve (messagePump) request"""

# pylint: disable=protected-access
import json
from unittest.mock import call, patch

import pytest

from lennoxs30api.s30api_async import (
    CLOUD_RETRIEVE_URL,
    USER_AGENT,
    LennoxCloudApiVersion,
    s30api_async,
)

from tests.conftest import loadfile


class RetrieveResponse:
    """Mocks a retrieve response"""

    def __init__(self, status=200, text='{"messages": []}'):
        self.status = status
        self.content_length = 0
        self._text = text

    async def text(self):
        """Response text"""
        return self._text


@pytest.mark.asyncio
async def test_retrieve_cloud_request():
    """Test the cloud retrieve url, headers and params"""
    api = s30api_async(username="pete@rager.com", password=None, app_id="myapp_id", ip_address=None)
    api.loginBearerToken = "bearer user-token"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = RetrieveResponse(200)
        assert await api.messagePump() is False
        assert mock_get.call_count == 1
        assert mock_get.call_args_list[0] == call(
            CLOUD_RETRIEVE_URL,
            headers={
                "Authorization": "bearer user-token",
                "User-Agent": USER_AGENT,
                "Accept": "*.*",
                "Accept-Language": "en-US;q=1",
                "Accept-Encoding": "gzip, deflate",
            },
            params={
                "Direction": "Oldest-to-Newest",
                "MessageCount": "10",
                "StartTime": "1",
                "LongPollingTimeout": "0",
            },
        )


@pytest.mark.asyncio
async def test_retrieve_cloud_v2_headers_match_app_capture():
    """V2 (prod4) retrieve sends the same headers as the app's captured traffic"""
    api = s30api_async(
        username="user@example.com",
        password=None,
        app_id="mapp0645234745347963780",
        ip_address=None,
        cloud_api_version=LennoxCloudApiVersion.V2,
    )
    api.loginBearerToken = "bearer user-token"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = RetrieveResponse(status=204)
        await api.messagePump()
    _, kwargs = mock_get.call_args_list[0]
    assert {k.lower(): v for k, v in kwargs["headers"].items()} == {
        "authorization": "bearer user-token",
        "user-agent": "lx_ic3_mobile_appstore/4.75.0033 (iPad; iOS 26.6.1; Scale/2.00)",
        "accept": "*/*",
        "accept-language": "en-US;q=1",
        "accept-encoding": "gzip, deflate",
        "content-type": "application/json",
        "app-gen-supported": "u-app",
        "app-os": "ios",
        "app-os-version": "26.6.1",
        "app-version": "4.75.0033",
        "device": "tablet",
        "request-channel": "mobileapp",
    }


@pytest.mark.asyncio
async def test_retrieve_cloud_http_204_returns_false():
    """Test a cloud retrieve with no content"""
    api = s30api_async(username="pete@rager.com", password=None, app_id="myapp_id", ip_address=None)
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = RetrieveResponse(204, text=None)
        assert await api.messagePump() is False
        assert mock_get.call_args_list[0][1]["params"]["LongPollingTimeout"] == "0"


@pytest.mark.asyncio
async def test_retrieve_cloud_messages_are_processed():
    """Test messages returned by a cloud retrieve are passed to processMessage"""
    api = s30api_async(username="pete@rager.com", password=None, app_id="myapp_id", ip_address=None)
    messages = [{"SenderId": "a"}, {"SenderId": "b"}]
    with patch.object(api, "get") as mock_get, patch.object(api, "processMessage") as mock_process:
        mock_get.return_value = RetrieveResponse(200, text=json.dumps({"messages": messages}))
        assert await api.messagePump() is True
        assert [c[0][0] for c in mock_process.call_args_list] == messages


@pytest.mark.asyncio
async def test_retrieve_v2_recorded_reply():
    """A prod4 reply, trimmed and scrubbed from a recorded one, is parsed into the system"""
    api = s30api_async(
        username="user@example.com", password=None, app_id="myapp_id", ip_address=None, cloud_api_version=LennoxCloudApiVersion.V2
    )
    api.process_login_response(loadfile("login_response.json"))
    api.loginBearerToken = "bearer user-token"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = RetrieveResponse(text=json.dumps(loadfile("retrieve_v2.json")))
        assert await api.messagePump() is True

    system = api.getSystem("0000000-0000-0000-0000-000000000001")
    assert (system.name, system.temperatureUnit, system.indoorUnitType) == ("Test House", "F", "air handler")
    assert system.cloud_status == "online"
    zone = system.getZone(0)
    assert (zone.name, zone.temperature, zone.csp, zone.systemMode) == ("Zone 1", 52, 75, "off")
    assert system.equipment[0].equipment_type_name == "System"
    assert system.equipment[1].unit_model_number == "OUTDOOR-MODEL"


@pytest.mark.asyncio
@pytest.mark.parametrize("version", ["v1", "v2"])
async def test_retrieve_lan_long_poll_timeout(version):
    """A LAN retrieve uses the configured long poll delay, whichever cloud version is selected"""
    api = s30api_async(
        username=None,
        password=None,
        app_id="myapp_id",
        ip_address="10.0.0.1",
        long_poll_delay=7,
        cloud_api_version=version,
    )
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = RetrieveResponse(204, text=None)
        await api.messagePump()
        params = mock_get.call_args_list[0][1]["params"]
        assert params == {
            "Direction": "Oldest-to-Newest",
            "MessageCount": "10",
            "StartTime": "1",
            "LongPollingTimeout": "7",
        }
        assert mock_get.call_args_list[0][0][0] == api.url_retrieve
        assert "10.0.0.1" in api.url_retrieve
