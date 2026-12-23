"""Tests the cloud negotiate sequence"""

# pylint: disable=protected-access
from unittest.mock import AsyncMock, MagicMock, call, patch
import logging
import pytest
import aiohttp
from lennoxs30api.s30api_async import (
    CLOUD_NEGOTIATE_URL,
    s30api_async,
)


from lennoxs30api.s30exception import (
    EC_COMMS_ERROR,
    EC_NEGOTIATE,
    S30Exception,
)


class GoodResponse:
    """Mocks a good response"""

    def __init__(self, status=200):
        self.status_code = status

    @property
    def status(self) -> int:
        """Response code"""
        return self.status_code

    async def json(self):
        """Response JSON"""
        return {
            "ConnectionId": "12345",
            "ConnectionToken": "56789",
            "TryWebSockets": "true",
            "Url": "https://someurl.com",
        }

    async def text(self):
        """Response text"""
        return "this is the error"


@pytest.mark.asyncio
async def test_negotiate_debug_log_omits_login_token(caplog):
    """The called negotiate URL is logged without its query string, which carries the login token"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    api._session = MagicMock()
    api._session.get = AsyncMock(return_value=GoodResponse(200))
    with caplog.at_level(logging.DEBUG, logger="lennoxs30api.s30api_async"):
        await api.negotiate()
    assert "get url [" + CLOUD_NEGOTIATE_URL + "]" in caplog.text
    assert "ABCDEF" not in caplog.text


@pytest.mark.asyncio
async def test_negotiate_error_message_omits_login_token():
    """The negotiate failure message does not include the login token"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    api._session = MagicMock()
    api._session.get = AsyncMock(return_value=GoodResponse(500))
    with pytest.raises(S30Exception) as exc:
        await api.negotiate()
    assert exc.value.error_code == EC_NEGOTIATE
    assert "ABCDEF" not in exc.value.message
    assert CLOUD_NEGOTIATE_URL in exc.value.message

    """Test negotiate with http 200 response"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = GoodResponse(200)
        await api.negotiate()
        assert mock_get.call_count == 1
        assert mock_get.call_args_list[0] == call(
            CLOUD_NEGOTIATE_URL + "?clientProtocol=1.3.0.0&clientId=myapp_id_rager&Authorization=ABCDEF"
        )

        assert api._connectionId == "12345"
        assert api._connectionToken == "56789"
        assert api._tryWebsockets == "true"
        assert api._streamURL == "https://someurl.com"


@pytest.mark.asyncio
async def test_negotiate_url_encodes_client_id_and_token():
    """Test the clientId and Authorization query values are URI encoded"""
    api = s30api_async(username="pete@rager.com", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "AB+C/D=="
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = GoodResponse(200)
        await api.negotiate()
        assert mock_get.call_args_list[0] == call(
            CLOUD_NEGOTIATE_URL + "?clientProtocol=1.3.0.0&clientId=myapp_id_pete%40rager.com&Authorization=AB%2BC/D%3D%3D"
        )


@pytest.mark.asyncio
async def test_negotiate_local_no_request():
    """Test negotiate is skipped for a LAN connection"""
    api = s30api_async(username=None, password=None, app_id="myapp_id", ip_address="10.0.0.1")
    with patch.object(api, "get") as mock_get:
        await api.negotiate()
        assert mock_get.call_count == 0


@pytest.mark.asyncio
async def test_negotiate_400():
    """Tests negotiate with 400 error response"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = GoodResponse(400)
        with pytest.raises(S30Exception) as exc:
            await api.negotiate()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_NEGOTIATE
        assert api.url_negotiate in ex.message
        assert "400" in ex.message
        assert "this is the error" in ex.message


@pytest.mark.asyncio
async def test_negotiate_comms_error():
    """Test negotiate with a comms error"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    with patch.object(api, "get") as mock_get:
        mock_get.side_effect = aiohttp.ClientResponseError(
            status=400,
            request_info="myurl",
            headers={"header_1": "1", "header_2": "2"},
            message="some other error",
            history={},
        )
        with pytest.raises(S30Exception) as exc:
            await api.negotiate()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_COMMS_ERROR
        assert api.url_negotiate in ex.message
        assert "some other error" in ex.message


class BadResponse:
    """Class to mock a bad response"""

    def __init__(self, status=200):
        self.status_code = status

    @property
    def status(self) -> int:
        """Response status"""
        return self.status_code

    async def json(self):
        """Response JSON"""
        return {
            "ConnectionId1": "12345",
            "ConnectionToken": "56789",
            "TryWebSockets": "true",
            "Url": "https://someurl.com",
        }

    async def text(self):
        """Response Text"""
        return "this is the error"


@pytest.mark.asyncio
async def test_negotiate_200_bad_response():
    """Test negotiate with a bad response"""
    api = s30api_async(username="rager", password=None, app_id="myapp_id", ip_address=None)
    api.loginToken = "ABCDEF"
    with patch.object(api, "get") as mock_get:
        mock_get.return_value = BadResponse(200)
        with pytest.raises(S30Exception) as exc:
            await api.negotiate()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_NEGOTIATE
        assert "['ConnectionId']" in ex.message
        assert "TryWebSockets" in ex.message
