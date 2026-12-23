# AGENTS.md

Guidance for people and coding agents working on this repository. It covers what the code does not make obvious. For what the library does and how to use it, see [README.md](README.md).

## Setup

Use Python 3.14, CI runs the version in `.python-version`. From the repository root:

```bash
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt  # also installs this package in editable mode
```

To try a change in the integration, run `pip install -e <path to this repository>` in the integration's environment. It then uses whichever branch is checked out here.

## Checks

Use the `.venv` above. Another active environment, such as the integration's, can cause false test failures.

```bash
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format <files you changed>
```

Formatting the whole repository also rewrites files unrelated to your change.

## Layout

- `lennoxs30api/s30api_async.py`: connection, message handling, `lennox_system` and `lennox_zone`.
- Differences between cloud API versions belong in `CloudApiProfile` (`V1_PROFILE`, `V2_PROFILE`). Add a field there instead of testing the version where it is used.
- `tests/messages/`: recorded payloads. `simulator/`: imitates a thermostat on a local connection.

## Compatibility

- The [Home Assistant integration](https://github.com/PeteRager/lennoxs30) depends on this library and pins an exact version.
- Names without a leading underscore are public, because the package imports them all.
- Changes in behavior, such as what `config_complete()` waits for, callback names or defaults, affect the integration. Call them out in the pull request and release notes.
- `cloud_api_version` must never affect local connections.
- V2 work must not change what V1 sends. The tests assert exact URLs, parameters, headers and bodies.

## Thermostat data

- Data arrives in several messages, in no guaranteed order, and updates can be partial. Never assume that the first message holds the whole configuration, or that an item in it is complete.
- Local messages use `SenderID`, cloud messages use `SenderId`.
- A local thermostat holds a long poll until there is data. The V2 cloud answers at once.

## Application id

- Keep it stable for a given system. Do not generate a new one for each run or test, the number of subscribers appears to be limited ([#101](https://github.com/PeteRager/lennoxs30api/issues/101)).
- Changing a default id changes it for every user who relies on it.

## Private data

- Logs and traffic captures can hold passwords, tokens and personal data. Keep them in `.log/`, which git ignores. Never commit them or paste them into issues.
- Scrub test fixtures of tokens, email addresses, street addresses, system ids, application ids and serial numbers.
- Log message payloads with `message_logger()`, so that redaction applies. Do not add private data to other log lines or error messages.
- The `CERTIFICATE` constant is intentional. It is the certificate the Lennox mobile app presents, and authentication needs it.

## Errors

Raise `S30Exception` with an `EC_` code from `s30exception.py`. Callers act on `error_code`, for example they log in again on `EC_UNAUTHORIZED`.

## Testing against a real account

Ask the account owner first: commands change a real thermostat. Use one application id, and do not run two clients with the same id at once.

## Releasing

1. Set the version in `setup.py` and `lennoxs30api/__init__.py`.
2. Add the changes to `release_notes.md`.
3. Check `README.md`. It is also the PyPI project page, so use full URLs for links.
4. Tag the release with the version number and publish to PyPI. CI only runs checks.
5. Then update the pinned version in the integration's `manifest.json` and `requirements.txt`.
