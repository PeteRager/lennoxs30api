# Cloud API

Lennox does not document its cloud API and can change it at any time. These notes record what was observed in December 2026, from traffic of the Lennox Home iOS app (4.75.0033), static analysis of the Android app (4.60.0115) and tests with this library.

The URLs, headers and parameter names that the library sends are in `V1_PROFILE` and `V2_PROFILE` in [s30api_async.py](../s30api_async.py). These notes cover what the code does not show.

## Why there are two versions

The apps moved to the `*.prod4.myicomfort.com` hosts (V2). The V1 hosts still answer, but on a moved account they are no longer fed with data ([#101](https://github.com/PeteRager/lennoxs30api/issues/101)):

- `authenticate`, `login` and `requestData` succeed.
- `retrieve` always returns `{"messages":[]}`.
- The presence request can report an online thermostat as `offline`.
- `publish` was reported to still reach the thermostat.

Nothing returns an error.

## V2 sequence

The order in which the iOS app calls the cloud:

| Call           | Notes                                                                                               |
| -------------- | --------------------------------------------------------------------------------------------------- |
| `authenticate` | Sends the app certificate, returns a token that lasts 1 hour. No application id.                    |
| `login`        | Returns the homes, systems, presence, a 15 day user token and a refresh token. First use of the id. |
| `requestData`  | Presence, `TargetID` is `ic3server`.                                                                |
| `retrieve`     | Polled from here on.                                                                                |
| `requestData`  | Subscribe, `TargetID` is the sysId and `AdditionalParameters` holds a `JSONPath`.                   |
| `requestData`  | Weather, `TargetID` is `ic3Weather`.                                                                |
| `publish`      | Commands.                                                                                           |
| `logout`       | No body.                                                                                            |

There is no `negotiate` call. While it holds a user token the app skips `authenticate` and `login` on launch.

With the thermostat offline the app was not seen to subscribe.

### requestData and publish responses

The responses look like `{"code":1,"message":...,"retry_after":0}`. `message` differs by request, so do not test it for `"Ok"`:

| Request   | `message`                          |
| --------- | ---------------------------------- |
| Subscribe | `"Ok"`                             |
| Weather   | `null`                             |
| Publish   | `""`                               |
| Presence  | The presence data as a JSON string |

### retrieve

- A message is consumed when it is read, it is not delivered again.
- The iOS app sends `LongPollingTimeout=10` on the first polls after launch and `1` after that. Its `startTime` is about 30 seconds before now, in seconds.
- The library sends `startTime=1`, which also works.
- The Android app capitalizes the parameter names and sends `StartTime` in milliseconds, so the server appears to accept either form.

### Repeated data on connect

When a client connects, the cloud also sends data that was not asked for, so the same data arrives more than once. A tag in the `MessageId` tells these messages apart. Later updates have none of these tags.

| Tag      | Content                                                                                                         |
| -------- | --------------------------------------------------------------------------------------------------------------- |
| `C-HSD`  | Part of `system`. The `MessageId` holds a GUID for this message.                                                |
| `LR-HSD` | `system`, `zones`, `schedules` and `occupancy`, without being asked. The `MessageId` holds the GUID of a `C-HSD`. |
| `R-HSD`  | A reply to a subscribe. The `MessageId` holds the `MessageID` of that `requestData` call.                       |

Each `C-HSD` brings one `LR-HSD`:

- The iOS app, already signed in, got one of each. Counting the reply to its subscribe, it received the four sections twice.
- The library got two of each, so it received the four sections three times. Going by the timestamps, one `C-HSD` follows `login` and the other the presence request. That `login` causes one is an inference and has not been tested.

The order of the subscribe topics does not cause this. The `LR-HSD` messages were created before the library sent its first subscribe, and the app, which uses a different order, gets one too. The order only decides which reply holds which section.

The copies matched, apart from small changes in live sensor readings. Each message has its own `MessageId`, so this is not redelivery. The library processes every copy. It still subscribes to the four sections, as the app does, and does not rely on the unrequested ones.

## Application id

- The client makes up its own id. No registration call was found, the id is first sent in the `login` form.
- The iOS app's ids are `mapp` plus 17 or 19 digits. An iPhone had 17 digits and an iPad had 19, starting with `0`. `generate_v2_app_id()` uses the iPad form. An id survived reinstalling the app, and each device had its own. The Android app derives its id from `ANDROID_ID`.
- The digits are also the `deviceId` in Smart Away participation commands. On logout the app publishes `participate: false` for it.
- `login` succeeds with any id. An id that does not work fails silently.

Why some ids receive nothing is not known. In [#101](https://github.com/PeteRager/lennoxs30api/issues/101) only the phone app's id received data, and a copy with one digit changed did not. In later tests on another account a changed id did work. The theory, which is unproven, is that there are a limited number of subscriber slots and that the first account had used them up by creating a new id on every connection. So keep the id stable, and do not create new ids while testing.

## Finding out why no data arrives

A weather request is answered by the cloud, not by the thermostat, so it tests the message queue even when the thermostat is offline. After `serverConnect()`:

```python
await api.requestDataHelper(
    "ic3Weather",
    '"AdditionalParameters":{"city":"<city>","state":"<state>","zip":"<zip>","country":"US",'
    '"type":"ZipcodeBased","provider":"AccuWeather","language":"english"}',
)
```

Then call `messagePump()` for 30 seconds. A `PropertyChange` message with `Data.weather` shows that the queue for this application id works.

## Parts of the app's API that the library does not use

- `GET /v1/user` and `GET /v1/user/homes` on `gatewaymobile.prod4.myicomfort.com`.
- The refresh token. When the user token is rejected the caller connects again.
- Push notification registration on `dealerremoteinapi.myicomfort.com`.
- A second, realtime connection through `plantdevices.myicomfort.com` using OpenDDS with DDS-Security. [challgren/lennox-dds](https://github.com/challgren/lennox-dds) implements it and may be a starting point if the message API stops working. It needs native OpenDDS libraries.

## Capturing the app's traffic

Put a proxy such as Burp or mitmproxy between the phone and the internet.

- A capture that includes a login holds the account password in clear text, as well as tokens. Keep captures in `.log/`, which git ignores, and do not share them.
- Check what your redaction removes. A `SenderID` is `<app_id>_<email>`, and a pattern for email addresses can swallow the application id with it.
