# Version 0.3.3

## Bring your own client session

`s30api_async`, `local()` and `cloud()` accept an aiohttp `ClientSession` as `session`. This allows mDNS (`.local`) thermostat addresses when the session can resolve them, such as a Home Assistant session.

The library never closes a session it was given, and reuses it on reconnect. It sets the timeout, certificate verification and `raise_for_status` on each request. The session's headers and cookies apply, so requests may carry a different `User-Agent`.

Nothing changes when `session` is not passed.

# Version 0.3.2

## Application id generator

`s30api_async.generate_v2_app_id()` returns a random application id for the cloud V2 API. Call it once when a connection is set up, save the result and pass it as `app_id` from then on.

`s30api_async.identify_app_id(app_id)` returns `LennoxCloudApiVersion.V1` or `LennoxCloudApiVersion.V2` when the id has that format, and `None` when it matches neither.

**Full Changelog**: https://github.com/PeteRager/lennoxs30api/compare/0.3.1...0.3.2

# Version 0.3.1

## Separate local and cloud constructors

`s30api_async.local()` and `s30api_async.cloud()` take only the arguments that apply to the connection type:

```python
api = s30api_async.local("192.168.1.50")
api = s30api_async.cloud(email, password, cloud_api_version="v2")
```

- `cloud()` requires `cloud_api_version`.
- A missing `ip_address`, `username`, `password` or `cloud_api_version` raises `S30Exception` with `EC_BAD_PARAMETERS`.
- The existing constructor still works.

## Publish callback

`api.register_publish_callback(func)` calls `func(sysId)` after each command the server accepts, so a client can poll sooner for the result without adding code to every command. One method call can send several commands.

## Changes in behavior

- **`cloud_api_version` applies only to cloud connections.** It now defaults to `None`, which means `v1` on a cloud connection. On a local connection `api.cloud_api_version` is now `None` instead of `v1`, and any value passed is ignored.
- **Optional arguments.** `username`, `password` and `app_id` now default to `None`, so a local connection is `s30api_async(ip_address="192.168.1.50")`. Existing calls work as before.

**Full Changelog**: https://github.com/PeteRager/lennoxs30api/compare/0.3.0...0.3.1

# Version 0.3.0

## Lennox V2 cloud API

Lennox has moved its mobile cloud API to new hosts. The old hosts still answer `200 OK`, but on affected accounts no data arrives, see [#101](https://github.com/PeteRager/lennoxs30api/issues/101).

This release adds support for the new API. It is opt in, the default is still `v1`:

```python
api = s30api_async(email, password, app_id, cloud_api_version="v2")
```

- `cloud_api_version` accepts `"v1"`, `"v2"` or a `LennoxCloudApiVersion`. Any other value raises `ValueError`.
- Local (LAN) connections are not affected by this setting.
- The V2 cloud answers message retrieve requests at once, even with `long_poll_delay` set. How often you call `messagePump()` decides how quickly changes show up.

## Changes in behavior

- **Message logs are redacted by default.** `pii_message_logs` now defaults to `False`, so tokens, addresses and similar fields are redacted. Pass `True` for the old behavior. Redaction also no longer fails on a message that holds a list of plain values.
- **Default app id.** When `app_id` is `None`, a fixed id is now used for each connection type (LAN, cloud V1 and cloud V2). Before, a new id was generated on every run. Keep the id stable for a given system. Clients that share an account and run at the same time should each pass their own id.
- **Cloud setup waits for equipment.** `config_complete()` on a cloud connection now also requires the controller equipment, for both V1 and V2. This fixes callers setting up devices before the equipment data has arrived ([lennoxs30#432](https://github.com/PeteRager/lennoxs30/issues/432)).
- **Late reminders.** A system now runs its update callbacks with `reminders` when a reminder appears or becomes usable.
- **No session.** Calls made before connecting or after shutdown now raise `S30Exception` with `EC_COMMS_ERROR`, instead of `AttributeError`.

## Diagnostics

- The registered and called URLs are logged, along with the status and message count of each message retrieve.

## Development

- The async sample uses the V2 cloud API, prompts for credentials and writes its log to the ignored `.log/` directory.
- The simulator can delay BLE data for testing.
- Added tests for the exact cloud requests, and `pytest` now runs without extra flags.

**Full Changelog**: https://github.com/PeteRager/lennoxs30api/compare/0.2.27...0.3.0
