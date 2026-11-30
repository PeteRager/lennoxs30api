"""Test resetting the parameters of a piece of equipment"""

import json
from unittest.mock import patch

import pytest
from lennoxs30api import s30api_async
from lennoxs30api.s30api_async import (
    LENNOX_EQUIPMENT_TYPE_SUBNET_CONTROLLER,
    lennox_system,
)
from lennoxs30api.s30exception import EC_BAD_PARAMETERS, S30Exception


@pytest.mark.asyncio
async def test_reset_equipment_parameters(api: s30api_async):
    """Reset is sent with the equipment type of the requested equipment"""
    system: lennox_system = api.system_list[0]
    equipment = system.equipment[1]
    assert equipment.equipType is not None
    assert equipment.equipType != LENNOX_EQUIPMENT_TYPE_SUBNET_CONTROLLER
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        await system.reset_equipment_parameters(1)
        assert mock_message_helper.call_count == 1

        arg0 = mock_message_helper.await_args[0][0]
        assert arg0 == system.sysId
        arg1 = mock_message_helper.await_args[0][1]
        jsbody = json.loads("{" + arg1 + "}")
        assert mock_message_helper.call_args_list[0][1]["additional_parameters"] == "/systemControl"

        system_control = jsbody["Data"]["systemControl"]
        assert len(system_control) == 1
        parameter_reset = system_control["parameterReset"]
        assert len(parameter_reset) == 2
        assert parameter_reset["et"] == equipment.equipType
        assert parameter_reset["resetAll"] is False


@pytest.mark.asyncio
async def test_reset_equipment_parameters_bad_equipment(api: s30api_async):
    """Unknown equipment is rejected and nothing is sent"""
    system: lennox_system = api.system_list[0]
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await system.reset_equipment_parameters(10)
        assert mock_message_helper.call_count == 0
    ex: S30Exception = exc.value
    assert ex.error_code == EC_BAD_PARAMETERS
    assert ex.reference == 1
    assert "cannot find equipment" in ex.message
    assert "10" in ex.message


@pytest.mark.asyncio
async def test_reset_equipment_parameters_subnet_controller(api: s30api_async):
    """The controller itself (equipment type 0) is rejected and nothing is sent"""
    system: lennox_system = api.system_list[0]
    equipment = system.equipment[0]
    assert equipment.equipType == LENNOX_EQUIPMENT_TYPE_SUBNET_CONTROLLER
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await system.reset_equipment_parameters(0)
        assert mock_message_helper.call_count == 0
    ex: S30Exception = exc.value
    assert ex.error_code == EC_BAD_PARAMETERS
    assert ex.reference == 2
    assert "not supported" in ex.message
    assert "equipType [0]" in ex.message


@pytest.mark.asyncio
async def test_reset_equipment_parameters_no_equipment_type(api: s30api_async):
    """Equipment whose type is not known is rejected and nothing is sent"""
    system: lennox_system = api.system_list[0]
    equipment = system.equipment[1]
    equipment.equipType = None
    with patch.object(api, "publishMessageHelper") as mock_message_helper:
        with pytest.raises(S30Exception) as exc:
            await system.reset_equipment_parameters(1)
        assert mock_message_helper.call_count == 0
    ex: S30Exception = exc.value
    assert ex.error_code == EC_BAD_PARAMETERS
    assert ex.reference == 2
    assert "not supported" in ex.message
    assert "equipType [None]" in ex.message
