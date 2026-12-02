"""Tests temperature and humidity setpoints"""

import json
from unittest.mock import patch

import pytest
from lennoxs30api.s30api_async import lennox_zone, s30api_async, lennox_system
from lennoxs30api.s30exception import EC_BAD_PARAMETERS, S30Exception


@pytest.mark.asyncio
async def test_hsp_f(api: s30api_async):
    """Test setting heat setpoint f"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hsp=74)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 74
        assert t_period["hspC"] == 23.5
        assert t_period["csp"] == 77
        assert t_period["cspC"] == 25.0
        schedule = lsystem.getSchedule(zone.getManualModeScheduleId())
        zperiod = schedule.getPeriod(0)
        assert t_period["csp"] == zperiod.csp
        assert t_period["cspC"] == zperiod.cspC


@pytest.mark.asyncio
async def test_hsp_f_adjust_csp(api: s30api_async):
    """Test setting heat setpoint f adjust the CSP"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hsp=75)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 75
        assert t_period["hspC"] == 24
        assert t_period["csp"] == 78
        assert t_period["cspC"] == 25.5


@pytest.mark.asyncio
async def test_hsp_c(api: s30api_async):
    """Test setting heat setpoint c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hspC=23.5)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 74
        assert t_period["hspC"] == 23.5
        schedule = lsystem.getSchedule(zone.getManualModeScheduleId())
        zperiod = schedule.getPeriod(0)

        assert t_period["csp"] == zperiod.csp
        assert t_period["cspC"] == zperiod.cspC


@pytest.mark.asyncio
async def test_hsp_c_adjust_csp(api: s30api_async):
    """Test setting heat setpoint c adjusts the cool setpoint"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hspC=24.0)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 75
        assert t_period["hspC"] == 24
        assert t_period["csp"] == 78
        assert t_period["cspC"] == 25.5


@pytest.mark.asyncio
async def test_csp_f(api: s30api_async):
    """Test cool setpoint f"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_csp=67)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 67
        assert t_period["cspC"] == 19.5
        schedule = lsystem.getSchedule(zone.getManualModeScheduleId())
        zperiod = schedule.getPeriod(0)

        assert t_period["hsp"] == zperiod.hsp
        assert t_period["hspC"] == zperiod.hspC


@pytest.mark.asyncio
async def test_csp_f_adjust_hsp(api: s30api_async):
    """Test cool setpoint f"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_csp=66)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 66
        assert t_period["cspC"] == 19.0
        assert t_period["hsp"] == 63
        assert t_period["hspC"] == 17.5


@pytest.mark.asyncio
async def test_csp_c(api: s30api_async):
    """Test cool setpoint c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.single_setpoint_mode is False
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_cspC=19.5)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 67
        assert t_period["cspC"] == 19.5
        schedule = lsystem.getSchedule(zone.getManualModeScheduleId())
        zperiod = schedule.getPeriod(0)

        assert t_period["hsp"] == zperiod.hsp
        assert t_period["hspC"] == zperiod.hspC


@pytest.mark.asyncio
async def test_csp_c_adjust_hsp(api: s30api_async):
    """Test cool setpoint c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.single_setpoint_mode is False
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_cspC=19)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 66
        assert t_period["cspC"] == 19
        assert t_period["hsp"] == 63
        assert t_period["hspC"] == 17.5


@pytest.mark.asyncio
async def test_hcsp_f(api: s30api_async):
    """Test heat and cool setpoints f"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False

    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hsp=64, r_csp=78)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 78
        assert t_period["cspC"] == 25.5
        assert t_period["hsp"] == 64
        assert t_period["hspC"] == 18
        assert len(t_period) == 4


@pytest.mark.asyncio
async def test_hcsp_f_exception(api: s30api_async):
    """Test heat and cool setpoints c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False

    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_setpoint(r_hsp=67, r_csp=69)
        ex: S30Exception = exc.value
        assert "67" in ex.message
        assert "69" in ex.message
        assert "3" in ex.message
        assert mock_message_helper.call_count == 0


@pytest.mark.asyncio
async def test_hcsp_c(api: s30api_async):
    """Test heat and cool setpoints c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False

    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hspC=18, r_cspC=25.5)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 78
        assert t_period["cspC"] == 25.5
        assert t_period["hsp"] == 64
        assert t_period["hspC"] == 18
        assert len(t_period) == 4


@pytest.mark.asyncio
async def test_hcsp_c_exception(api: s30api_async):
    """Test heat and cool setpoints c"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False

    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_setpoint(r_hspC=18, r_cspC=19)
        ex: S30Exception = exc.value
        assert "18" in ex.message
        assert "19" in ex.message
        assert "1.5" in ex.message
        assert mock_message_helper.call_count == 0


@pytest.mark.asyncio
async def test_sp_f(api_single_setpoint: s30api_async):
    """Test single setpoint f"""
    api = api_single_setpoint
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is True
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_sp=78)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["sp"] == 78
        assert t_period["spC"] == 25.5
        assert len(t_period) == 2


@pytest.mark.asyncio
async def test_sp_c(api_single_setpoint: s30api_async):
    """Test single setpoint c"""
    api = api_single_setpoint
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is True
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_spC=25.5)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["sp"] == 78
        assert t_period["spC"] == 25.5
        assert len(t_period) == 2


@pytest.mark.asyncio
async def test_override(api: s30api_async):
    """Test schedule override"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    zone: lennox_zone = lsystem.getZone(0)
    # In the default config all zones are in manual mode, here we fake it to follow the
    # "summer" scheduled such that an override schedule will need to be created.
    zone.scheduleId = 1
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hsp=71)
        assert mock_message_helper.call_count == 2

        # First message should be the configuration of the schedule override
        m1 = mock_message_helper.call_args_list[0]
        sys_id = m1.args[0]
        message = m1.args[1]
        assert sys_id == lsystem.sysId
        jsbody = json.loads("{" + message + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getOverrideScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 71
        assert t_period["hspC"] == 21.5
        assert t_period["desp"] == zone.desp
        assert t_period["cspC"] == zone.cspC
        assert t_period["csp"] == zone.csp
        assert t_period["sp"] == zone.sp
        assert t_period["husp"] == zone.husp
        assert t_period["humidityMode"] == zone.humidityMode
        assert t_period["systemMode"] == zone.systemMode
        assert t_period["spC"] == zone.spC
        assert t_period["startTime"] == zone.startTime
        assert t_period["fanMode"] == zone.fanMode

        # Second message should set the zone to follow this schedule
        m2 = mock_message_helper.call_args_list[1]
        sys_id = m2.args[0]
        message = m2.args[1]
        assert sys_id == lsystem.sysId
        jsbody = json.loads("{" + message + "}")

        t_zone = jsbody["Data"]["zones"][0]
        assert t_zone["id"] == zone.id
        hold = t_zone["config"]["scheduleHold"]
        assert hold["scheduleId"] == zone.getOverrideScheduleId()
        assert hold["exceptionType"] == "hold"
        assert hold["enabled"] is True
        assert hold["expiresOn"] == "0"
        assert hold["expirationMode"] == "nextPeriod"
        assert len(hold) == 5

    # Test a setpoint when the zone is already override
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        # Fake the zone to think it is in override mode.
        zone.scheduleId = zone.getOverrideScheduleId()
        await zone.perform_setpoint(r_csp=75)
        assert mock_message_helper.call_count == 1

        m1 = mock_message_helper.call_args_list[0]
        sys_id = m1.args[0]
        message = m1.args[1]
        assert sys_id == lsystem.sysId
        jsbody = json.loads("{" + message + "}")
        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getOverrideScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["csp"] == 75
        assert t_period["cspC"] == 24
        assert t_period["hsp"] == zone.hsp
        assert t_period["hspC"] == zone.hspC
        assert len(t_period) == 4


@pytest.mark.asyncio
async def test_setpoint_away_mode(api: s30api_async):
    """Test schedule override"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    lsystem.manualAwayMode = True
    zone: lennox_zone = lsystem.getZone(0)
    zone.scheduleId = 1
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(r_hsp=71)
        assert mock_message_helper.call_count == 1

        # First message should be the configuration of the schedule override
        m1 = mock_message_helper.call_args_list[0]
        sys_id = m1.args[0]
        message = m1.args[1]
        assert sys_id == lsystem.sysId
        jsbody = json.loads("{" + message + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getAwayModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["hsp"] == 71
        assert t_period["hspC"] == 21.5


@pytest.mark.asyncio
async def test_perform_schedule_setpoint_no_values(api: s30api_async):
    """Perform setpoing with no values"""
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is False
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await lsystem.perform_schedule_setpoint(0, 16)
        assert exc.value.error_code == EC_BAD_PARAMETERS
        assert mock_message_helper.call_count == 0


@pytest.mark.asyncio
async def test_set_humidify_setpoint(api_single_setpoint: s30api_async):
    """Test humidify setpoint"""
    api = api_single_setpoint
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is True
    zone: lennox_zone = lsystem.getZone(0)
    # Set the schedule to a preset, the humidty setpoint should always
    # go to the manual mnode schedule.
    zone.scheduleId = 1
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_humidify_setpoint(r_husp=40)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["husp"] == 40

    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_humidify_setpoint(r_husp=400)
        ex: S30Exception = exc.value
        assert ex.error_code == EC_BAD_PARAMETERS
        assert "400" in ex.message
        assert str(zone.maxHumSp) in ex.message
        assert str(zone.minHumSp) in ex.message
        assert mock_message_helper.call_count == 0

    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_humidify_setpoint(r_husp=4)
        ex: S30Exception = exc.value
        assert ex.error_code == EC_BAD_PARAMETERS
        assert "4" in ex.message
        assert str(zone.maxHumSp) in ex.message
        assert str(zone.minHumSp) in ex.message
        assert mock_message_helper.call_count == 0


@pytest.mark.asyncio
async def test_set_dehumidify_setpoint(api_single_setpoint: s30api_async):
    """Test setting the dehumidify setpoint"""
    api = api_single_setpoint
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.sysId == "0000000-0000-0000-0000-000000000001"
    assert lsystem.single_setpoint_mode is True
    zone: lennox_zone = lsystem.getZone(0)
    # Set the schedule to a preset, the humidty setpoint should always
    # go to the manual mnode schedule.
    zone.scheduleId = 1
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_humidify_setpoint(r_desp=60)
        mock_message_helper.assert_called_once()
        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == lsystem.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")

        t_schedule = jsbody["Data"]["schedules"][0]
        assert t_schedule["id"] == zone.getManualModeScheduleId()
        t_period = t_schedule["schedule"]["periods"][0]["period"]
        assert t_period["desp"] == 60

    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_humidify_setpoint(r_desp=400)
        ex: S30Exception = exc.value
        assert ex.error_code == EC_BAD_PARAMETERS
        assert "400" in ex.message
        assert str(zone.maxDehumSp) in ex.message
        assert str(zone.minDehumSp) in ex.message
        assert mock_message_helper.call_count == 0

    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_humidify_setpoint(r_desp=4)
        ex: S30Exception = exc.value
        assert ex.error_code == EC_BAD_PARAMETERS
        assert "4" in ex.message
        assert str(zone.maxDehumSp) in ex.message
        assert str(zone.minDehumSp) in ex.message
        assert mock_message_helper.call_count == 0

    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await zone.perform_humidify_setpoint()
        ex: S30Exception = exc.value
        assert ex.error_code == EC_BAD_PARAMETERS
        assert mock_message_helper.call_count == 0


def test_validate_setpoint_ranges_messages(api: s30api_async, api_single_setpoint: s30api_async):
    """Test the range errors name the limit that was checked and show its value"""
    zone: lennox_zone = api.system_list[0].getZone(0)
    assert (zone.minHsp, zone.maxHsp, zone.minCsp, zone.maxCsp) == (40, 90, 60, 99)
    assert (zone.minHspC, zone.maxHspC, zone.minCspC, zone.maxCspC) == (4.5, 32, 15.5, 37)

    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoint_ranges(r_hsp=39)
    assert exc.value.error_code == EC_BAD_PARAMETERS
    assert "minHsp [40]" in exc.value.message

    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoint_ranges(r_hspC=4)
    assert "minHspC [4.5]" in exc.value.message

    # the single setpoint range runs from the lowest heat setpoint to the highest cool setpoint
    zone = api_single_setpoint.system_list[0].getZone(0)
    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoint_ranges(r_sp=100)
    assert exc.value.message.startswith("validate_setpoint_ranges")
    assert "between [40] and [99]" in exc.value.message

    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoint_ranges(r_spC=37.5)
    assert "between [4.5] and [37]" in exc.value.message
def _published_period(mock_message_helper) -> dict:
    jsbody = json.loads("{" + mock_message_helper.await_args[0][1] + "}")
    return jsbody["Data"]["schedules"][0]["schedule"]["periods"][0]["period"]


@pytest.mark.parametrize(
    "fixture,kwargs",
    [
        ("api", {"r_sp": 70}),
        ("api", {"r_spC": 21}),
        ("api", {}),
        ("api_single_setpoint", {}),
        ("api_single_setpoint", {"r_sp": 70, "r_hsp": 70}),
        ("api_single_setpoint", {"r_sp": 70, "r_hspC": 21}),
        ("api_single_setpoint", {"r_sp": 70, "r_csp": 70}),
        ("api_single_setpoint", {"r_sp": 70, "r_cspC": 21}),
    ],
)
def test_validate_setpoints_wrong_mode(request, fixture, kwargs):
    """Test setpoints that do not match the single / dual setpoint mode are rejected"""
    zone: lennox_zone = request.getfixturevalue(fixture).system_list[0].getZone(0)
    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoints(**kwargs)
    assert exc.value.error_code == EC_BAD_PARAMETERS
    assert exc.value.reference == 2


@pytest.mark.parametrize(
    "fixture,kwargs,reference",
    [
        ("api", {"r_csp": 59}, 1),
        ("api", {"r_csp": 100}, 2),
        ("api", {"r_hsp": 39}, 3),
        ("api", {"r_hsp": 91}, 2),
        ("api", {"r_cspC": 15}, 1),
        ("api", {"r_cspC": 37.5}, 2),
        ("api", {"r_hspC": 4}, 3),
        ("api", {"r_hspC": 32.5}, 2),
        ("api_single_setpoint", {"r_sp": 39}, 2),
        ("api_single_setpoint", {"r_sp": 100}, 2),
        ("api_single_setpoint", {"r_spC": 4}, 2),
        ("api_single_setpoint", {"r_spC": 37.5}, 2),
    ],
)
def test_validate_setpoints_out_of_range(request, fixture, kwargs, reference):
    """Test each setpoint is checked against the zone limits"""
    zone: lennox_zone = request.getfixturevalue(fixture).system_list[0].getZone(0)
    assert (zone.minHsp, zone.maxHsp, zone.minCsp, zone.maxCsp) == (40, 90, 60, 99)
    assert (zone.minHspC, zone.maxHspC, zone.minCspC, zone.maxCspC) == (4.5, 32, 15.5, 37)
    with pytest.raises(S30Exception) as exc:
        zone.validate_setpoints(**kwargs)
    assert exc.value.error_code == EC_BAD_PARAMETERS
    assert exc.value.reference == reference
    assert str(next(iter(kwargs.values()))) in exc.value.message


@pytest.mark.parametrize(
    "fixture,kwargs",
    [
        ("api", {"r_hsp": 40}),
        ("api", {"r_hsp": 90}),
        ("api", {"r_csp": 60}),
        ("api", {"r_csp": 99}),
        ("api", {"r_hspC": 4.5}),
        ("api", {"r_hspC": 32}),
        ("api", {"r_cspC": 15.5}),
        ("api", {"r_cspC": 37}),
        ("api", {"r_hsp": 70, "r_csp": 73}),
        ("api", {"r_hspC": 20, "r_cspC": 21.5}),
        # The single setpoint range is the lowest heat setpoint to the highest cool setpoint
        ("api_single_setpoint", {"r_sp": 40}),
        ("api_single_setpoint", {"r_sp": 99}),
        ("api_single_setpoint", {"r_spC": 4.5}),
        ("api_single_setpoint", {"r_spC": 37}),
    ],
)
def test_validate_setpoints_limits_inclusive(request, fixture, kwargs):
    """Test setpoints exactly on the zone limits and deadband are accepted"""
    zone: lennox_zone = request.getfixturevalue(fixture).system_list[0].getZone(0)
    zone.validate_setpoints(**kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs,expected",
    [
        # Fahrenheit is rounded to a whole degree, celsius is converted from the unrounded fahrenheit
        ({"r_hsp": 70.4, "r_csp": 79.6}, {"hsp": 70, "hspC": 21.5, "csp": 80, "cspC": 26.5}),
        # Celsius is rounded to 0.5, fahrenheit is converted from the unrounded celsius
        ({"r_hspC": 21.3, "r_cspC": 26.8}, {"hsp": 70, "hspC": 21.5, "csp": 80, "cspC": 27.0}),
        # When both units are given each is sent as given, without conversion
        ({"r_hsp": 70, "r_hspC": 22, "r_csp": 80, "r_cspC": 26}, {"hsp": 70, "hspC": 22.0, "csp": 80, "cspC": 26.0}),
        # Heat and cool are resolved independently
        ({"r_hsp": 64, "r_cspC": 25.5}, {"hsp": 64, "hspC": 18.0, "csp": 78, "cspC": 25.5}),
        ({"r_hspC": 18, "r_csp": 78}, {"hsp": 64, "hspC": 18.0, "csp": 78, "cspC": 25.5}),
    ],
)
async def test_perform_setpoint_dual_conversions(api: s30api_async, kwargs, expected):
    """Test the rounding and unit conversion of dual setpoints"""
    zone: lennox_zone = api.system_list[0].getZone(0)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(**kwargs)
    assert _published_period(mock_message_helper) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs,expected",
    [
        ({"r_sp": 72.6}, {"sp": 73, "spC": 22.5}),
        ({"r_spC": 22.7}, {"sp": 73, "spC": 22.5}),
        ({"r_sp": 72, "r_spC": 23}, {"sp": 72, "spC": 23.0}),
    ],
)
async def test_perform_setpoint_single_conversions(api_single_setpoint: s30api_async, kwargs, expected):
    """Test the rounding and unit conversion of the single setpoint"""
    zone: lennox_zone = api_single_setpoint.system_list[0].getZone(0)
    with patch.object(api_single_setpoint, "publishMessageHelper") as mock_message_helper:
        await zone.perform_setpoint(**kwargs)
    assert _published_period(mock_message_helper) == expected


@pytest.mark.asyncio
async def test_perform_setpoint_no_values(api: s30api_async, api_single_setpoint: s30api_async):
    """Test calling perform_setpoint with no setpoints is rejected in both setpoint modes"""
    for test_api in (api, api_single_setpoint):
        zone: lennox_zone = test_api.system_list[0].getZone(0)
        with patch.object(test_api, "publishMessageHelper") as mock_message_helper:
            with pytest.raises(S30Exception) as exc:
                await zone.perform_setpoint()
            assert exc.value.error_code == EC_BAD_PARAMETERS
            assert mock_message_helper.call_count == 0

    # Validation makes the "neither unit given" single setpoint branch unreachable; bypass it to
    # pin that branch's behavior of sending no single setpoint.
    lsystem: lennox_system = api_single_setpoint.system_list[0]
    zone: lennox_zone = lsystem.getZone(0)
    with patch.object(zone, "validate_setpoints"), patch.object(lsystem, "perform_schedule_setpoint") as mock_setpoint:
        await zone.perform_setpoint()
    assert mock_setpoint.await_args.kwargs["sp"] is None
    assert mock_setpoint.await_args.kwargs["spC"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kwargs,expected",
    [
        ({"r_husp": 15, "r_desp": 40}, {"husp": 15, "desp": 40}),
        ({"r_husp": 45, "r_desp": 60}, {"husp": 45, "desp": 60}),
        # Values are truncated to an integer before the range check
        ({"r_husp": 45.9, "r_desp": 60.9}, {"husp": 45, "desp": 60}),
    ],
)
async def test_perform_humidify_setpoint_limits(api: s30api_async, kwargs, expected):
    """Test humidity setpoints on the zone limits are accepted and sent together"""
    zone: lennox_zone = api.system_list[0].getZone(0)
    assert (zone.minHumSp, zone.maxHumSp, zone.minDehumSp, zone.maxDehumSp) == (15, 45, 40, 60)
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await zone.perform_humidify_setpoint(**kwargs)
    assert _published_period(mock_message_helper) == expected
