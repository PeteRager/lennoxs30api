# lennoxs30api

An asyncio Python library for Lennox iComfort smart thermostats. It reads system and zone data and sends commands, either through the Lennox cloud or directly over your local network.

It is the library behind the [Lennox S30 integration for Home Assistant](https://github.com/PeteRager/lennoxs30). If you use Home Assistant, you want the integration.

This is a community project. It is not affiliated with or supported by Lennox, and it uses interfaces that Lennox can change without notice.

## Supported thermostats

| Thermostat                | Local (LAN) | Cloud   |
| ------------------------- | ----------- | ------- |
| S30                       | Yes         | Yes     |
| E30                       | Yes         | Yes     |
| S40                       | Yes         | No      |
| M30                       | No          | Yes     |
| Armstrong Comfort Sync A3 | Yes         | Unknown |

Older Lennox thermostats use a different API, see [myicomfort](https://github.com/thevoltagesource/myicomfort).

## Install

```bash
pip install lennoxs30api
```

The library is tested with Python 3.14.

## Quick start

This connects to the Lennox cloud, waits for the configuration to arrive and prints each zone.

```python
import asyncio

from lennoxs30api import s30api_async


def is_ready(system):
    return system.config_complete() and any(zone.is_zone_active() for zone in system.zone_list)


async def main():
    api = s30api_async.cloud(
        "you@example.com",
        "your-password",
        cloud_api_version="v2",
    )
    try:
        await api.serverConnect()
        for system in api.system_list:
            await api.subscribe(system)

        # Data arrives as messages, so pump until every system is configured
        for _ in range(60):
            if all(is_ready(system) for system in api.system_list):
                break
            if not await api.messagePump():
                await asyncio.sleep(1)

        for system in api.system_list:
            print(system.name, system.outdoorTemperature, system.temperatureUnit)
            for zone in system.zone_list:
                if zone.is_zone_active():
                    print(
                        f"  {zone.name}: {zone.temperature}F {zone.humidity}% "
                        f"mode={zone.systemMode} cool={zone.csp} heat={zone.hsp}"
                    )
    finally:
        await api.shutdown()


asyncio.run(main())
```

## How it works

1. `serverConnect()` authenticates and logs in. After it, `api.system_list` holds a `lennox_system` for each thermostat.
2. `subscribe(system)` asks the thermostat to send its configuration and later changes.
3. `messagePump()` fetches waiting messages and applies them to the system and zone objects. It returns `True` if there were messages. Nothing changes unless you keep calling it.
4. Commands are sent separately. Their effect shows up in a later `messagePump()`.
5. `shutdown()` logs out and closes the connection.

## Cloud API version

Lennox has two generations of cloud API. Choose one with `cloud_api_version`:

| Value  | Description                                                             |
| ------ | ----------------------------------------------------------------------- |
| `"v1"` | The original API.                                                       |
| `"v2"` | The API on the `prod4` hosts, which the current Lennox mobile app uses. |

If login works but no data ever arrives, use `"v2"`. That is the sign of an account that Lennox has moved, see [issue #101](https://github.com/PeteRager/lennoxs30api/issues/101).

The V2 cloud answers `messagePump()` at once, even when there is nothing to send. Sleep between calls. A shorter sleep shows changes sooner and sends more requests to Lennox.

## Local connection

A local connection talks to the thermostat directly. It is faster than the cloud and needs no account. Give the thermostat a fixed IP address on your router.

```python
api = s30api_async.local("192.168.1.50")
```

Everything else works as in the quick start. There is one system, with the sysId `LCC`. `api.cloud_api_version` is `None`.

On a local connection `messagePump()` waits up to `long_poll_delay` seconds for a message, so changes arrive quickly.

A hostname works too, but aiohttp may not resolve mDNS (`.local`) names by itself. To use one, pass a [client session](#client-session) that can.

## Client session

By default the library creates an aiohttp `ClientSession` on each `serverConnect()` and closes it itself. You can pass your own instead:

```python
# In Home Assistant, this session resolves .local names
session = async_create_clientsession(hass)
api = s30api_async.local("thermostat.local", session=session)
```

- You own the session. The library reuses it on reconnect and never closes it, not even on `shutdown()`.
- The library sets the timeout, certificate verification and `raise_for_status` on each request, so the session's settings for them do not apply.
- The session's headers and cookies do apply. Do not share a cookie jar between accounts.

## Application id

The application id (`app_id`) identifies your client to Lennox. Messages for your client are kept under this id.

- **Keep it the same** every time you connect to a given system. Do not generate a new one for each run. The number of subscribers appears to be limited.
- **Use a different one for each client** that runs at the same time on one account. Two clients with the same id share a queue, and each misses messages the other receives. This includes the Lennox mobile app.
- **If you leave it out**, or pass `None`, a fixed default is used:

| Connection | Default                        |
| ---------- | ------------------------------ |
| Local      | `local`                        |
| Cloud V1   | `mapp079372367644467046827099` |
| Cloud V2   | `mapp0061224551791522029`      |

For your own cloud id, follow the same pattern: `mapp` followed by digits.

For cloud V2, `generate_v2_app_id()` returns a random id in the same format as the default. Call it once when a connection is first set up, save the result and use it from then on:

```python
app_id = s30api_async.generate_v2_app_id()  # save this with your configuration
api = s30api_async.cloud("you@example.com", "password", cloud_api_version="v2", app_id=app_id)
```

## Long running clients

Lennox servers return errors now and then, such as HTTP 502. Keep pumping through them, and reconnect when the login expires.

```python
import asyncio

from lennoxs30api import EC_UNAUTHORIZED, S30Exception


async def run(api):
    while True:
        try:
            await api.serverConnect()
            for system in api.system_list:
                await api.subscribe(system)
            while True:
                try:
                    if not await api.messagePump():
                        await asyncio.sleep(5)
                except S30Exception as e:
                    if e.error_code == EC_UNAUTHORIZED:
                        raise
                    print(e.as_string())
                    await asyncio.sleep(10)
        except S30Exception as e:
            print(e.as_string())
            await asyncio.sleep(60)
```

Errors are raised as `S30Exception`, with `error_code`, `reference` and `message`. The codes are defined in [s30exception.py](https://github.com/PeteRager/lennoxs30api/blob/main/lennoxs30api/s30exception.py). Common ones are `EC_AUTHENTICATE`, `EC_LOGIN`, `EC_UNAUTHORIZED`, `EC_COMMS_ERROR`, `EC_HTTP_ERR` and `EC_BAD_PARAMETERS`.

## Reading data

```python
system = api.system_list[0]
zone = system.getZone(0)
```

| Data        | Where to find it                                                                                                  |
| ----------- | ----------------------------------------------------------------------------------------------------------------- |
| System      | `name`, `productType`, `outdoorTemperature`, `indoorUnitType`, `outdoorUnitType`, `active_alerts`, `cloud_status` |
| Zone        | `name`, `temperature`, `humidity`, `systemMode`, `fanMode`, `humidityMode`, `csp`, `hsp`, `tempOperation`         |
| Schedules   | `system.getSchedules()`                                                                                           |
| Equipment   | `system.equipment`, with model and serial numbers, diagnostics and parameters                                     |
| Sensors     | `system.ble_devices`, indoor air quality (`iaq_*`), weather (`wt_env_*`)                                          |
| Maintenance | `system.reminders`, such as filters                                                                               |

Temperatures are available in both units, for example `temperature` and `temperatureC`, `csp` and `cspC`.

## Change notifications

Register a callback instead of checking for changes. The second argument limits it to the attributes you care about. Zones exist only after their data has arrived.

```python
from functools import partial


def zone_changed(zone):
    print(zone.name, zone.temperature, zone.systemMode)


for zone in system.zone_list:
    zone.registerOnUpdateCallback(partial(zone_changed, zone), ["temperature", "systemMode", "csp", "hsp"])

system.registerOnUpdateCallback(lambda: print(system.outdoorTemperature), ["outdoorTemperature"])
```

## Sending commands

```python
zone = system.getZone(0)

await zone.setHVACMode("cool")  # "off", "cool", "heat", "heat and cool", "emergency heat"
await zone.setFanMode("circulate")  # "on", "auto", "circulate"
await zone.perform_setpoint(r_csp=76)  # Fahrenheit, use r_cspC for Celsius
await zone.setManualMode()  # follow the manual settings instead of a schedule
await zone.setSchedule("summer")  # a schedule name from system.getSchedules()

await system.set_manual_away_mode(True)
await system.ventilation_timed(3600)  # seconds, on systems with ventilation
```

A command the equipment cannot do raises `S30Exception`, for example a heating mode on a system without heating.

A mode or setpoint change on a zone that is following a schedule creates a temporary override. In manual mode it changes the manual settings.

To react when a command is sent, for example by polling sooner to see its effect, register a callback. It runs after each command the server accepts and receives the `sysId` of the system the command was sent to. One method call can send several commands.

```python
command_sent = asyncio.Event()
api.register_publish_callback(lambda sys_id: command_sent.set())
```

## Options

Create the client with the method for your connection type. Arguments after the `*` are keyword only.

```text
s30api_async.cloud(username, password, *, cloud_api_version, ...)
s30api_async.local(ip_address, *, ...)
```

| Argument                | Method | Default   | Description                                                |
| ----------------------- | ------ | --------- | ---------------------------------------------------------- |
| `username`, `password`  | cloud  | required  | Lennox account                                             |
| `cloud_api_version`     | cloud  | required  | See [Cloud API version](#cloud-api-version)                |
| `ip_address`            | local  | required  | Thermostat address                                         |
| `protocol`              | local  | `"https"` | Use `"http"` with the simulator                            |
| `app_id`                | both   | `None`    | See [Application id](#application-id)                      |
| `long_poll_delay`       | both   | `15`      | Long poll time in seconds. No effect on cloud, see above   |
| `timeout`               | both   | `300`     | HTTP timeout in seconds                                    |
| `session`               | both   | `None`    | See [Client session](#client-session)                      |
| `pii_message_logs`      | both   | `False`   | `True` turns off redaction of private data in message logs |
| `message_debug_logging` | both   | `True`    | Log messages at debug level                                |
| `message_logging_file`  | both   | `None`    | Write messages to this file instead                        |

The constructor, `s30api_async(username, password, app_id, ip_address, ...)`, still works. It makes a local connection when `ip_address` is given, and otherwise a cloud connection where `cloud_api_version` defaults to V1.

`api.metrics.getMetricList()` returns counters for requests, errors and messages.

## Logging and privacy

The library uses standard Python `logging`.

**Debug logs contain private data.** Tokens, addresses and similar fields are redacted from logged messages by default. Your email address still appears in message and sender ids, and some error messages can contain private data. Review a log before you share it, and do not post logs publicly. Your password is not logged.

`pii_message_logs=True` turns redaction off. The log then includes your login tokens.

## Sample programs

[samples/test_async.py](https://github.com/PeteRager/lennoxs30api/blob/main/samples/test_async.py) is an interactive cloud client using V2. It asks for your email, password and application id, and writes its log to `.log/log.txt`.

```bash
python samples/test_async.py
```

Type a command and press enter. Press Ctrl-C to quit.

| Command                   | Effect                             |
| ------------------------- | ---------------------------------- |
| `cool`, `heat`, `off`     | Set the HVAC mode                  |
| `auto`, `on`, `circulate` | Set the fan mode                   |
| `csp 76`, `hsp 65`        | Set the cool or heat setpoint in F |

[samples/test_async_local.py](https://github.com/PeteRager/lennoxs30api/blob/main/samples/test_async_local.py) is the local version. Edit `IP_ADDRESS` and `APP_ID` at the top before running it. To use it with the simulator, set `IP_ADDRESS` to `"localhost:8080"` and `PROTOCOL` to `"http"`. It writes its log to `.log/`.

## Simulator

The simulator behaves like a thermostat on a local connection, so you can develop without one. From the root of the repository:

```bash
python -m aiohttp.web -H localhost -P 8080 simulator.main:init_func -c simulator/conf/config_heatpump_furnace.json
```

Then connect with:

```python
api = s30api_async.local("localhost:8080", protocol="http")
```

## Development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt  # also installs this package in editable mode

pytest
ruff check .
ruff format .

pre-commit install  # once per clone
```

Notes on the Lennox cloud are in [cloud_api.md](https://github.com/PeteRager/lennoxs30api/blob/main/lennoxs30api/docs/cloud_api.md). Notes on the Lennox data are in [datamodel.md](https://github.com/PeteRager/lennoxs30api/blob/main/lennoxs30api/docs/datamodel.md) and [system_control.md](https://github.com/PeteRager/lennoxs30api/blob/main/lennoxs30api/docs/system_control.md). Changes for each version are in [release_notes.md](https://github.com/PeteRager/lennoxs30api/blob/main/release_notes.md).

## Bugs and contributions

Open an [issue](https://github.com/PeteRager/lennoxs30api/issues) or send a pull request. For a bug, include:

- The library version and thermostat model
- Local or cloud, and the cloud API version
- A debug log, after reviewing it
- Code that reproduces the problem, if you can

## License

[MIT](https://github.com/PeteRager/lennoxs30api/blob/main/LICENSE)
