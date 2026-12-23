"""Tests lennox system methods"""

from lennoxs30api.s30api_async import lennox_system, s30api_async

from tests.conftest import loadfile


def test_config_complete_cloud_waits_for_controller_equipment():
    """A cloud system is not configured until the controller equipment has arrived"""
    api = s30api_async("myemail@email.com", "mypassword", None)
    api.process_login_response(loadfile("login_response.json"))
    lsystem: lennox_system = api.system_list[0]
    lsystem.processMessage(loadfile("system_04_furn_ac_zoning_config.json", lsystem.sysId))
    # A partial equipment update is not enough
    lsystem.processMessage({"Data": {"equipments": [{"id": 0, "equipment": {"diagnostics": []}}]}})
    assert lsystem.name is not None
    assert lsystem.config_complete() is False

    lsystem.processMessage(loadfile("system_04_furn_ac_zoning_equipment.json", lsystem.sysId))
    assert lsystem.config_complete() is True


def test_get_unique_id(api_system_04_furn_ac_zoning):
    """Tests the unique id is pulled differently for S40 vs S30"""
    api = api_system_04_furn_ac_zoning
    lsystem: lennox_system = api.system_list[0]
    assert lsystem.productType == "S30"
    assert lsystem.unique_id == "HD20H10111"
    lsystem.productType = "S40"
    assert lsystem.unique_id == "KL20H56000"
