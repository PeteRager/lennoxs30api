# System Control

`systemControl` is the object the S30 / S40 uses to receive commands that act on the controller and its equipment. Commands are published to the controller with `AdditionalParameters` set to `/systemControl`.

## It is not pushed

The controller does not send a message when `systemControl` changes. It only reports it in answer to a data request, for example when a client subscribes. It then shows the last value written to each command, whether that came from the panel or from an API client.

This matters when working out what a panel button does. Pressing the button leaves nothing in a message log at the time, but the value it wrote can be seen by comparing the `systemControl` reported before and after.

## parameterUpdate

```json
{ "systemControl": { "parameterUpdate": { "et": 22, "pid": 182, "value": "1" } } }
```

Sets an equipment parameter. `et` is the equipment type (`equipType`), not the equipment id.

API: `lennox_system.set_equipment_parameter_value(equipment_id, pid, value)`

## parameterReset

```json
{ "systemControl": { "parameterReset": { "et": 22, "resetAll": false } } }
```

Resets the parameters of one piece of equipment to their defaults. This is what the panel sends for its per equipment reset, for example **Reset Zoning Control** under Settings / Advanced Settings / Service Control Center / Comm. Equip. `et` is the equipment type (`equipType`), not the equipment id.

API: `lennox_system.reset_equipment_parameters(equipment_id)`

The API looks up the equipment type from the equipment id and always sends `resetAll` as `false`. It will not send the command for the controller itself, equipment type 0.

### Observed behavior

Tested on an S40 with a Smart Zoning controller, model 103916-03, equipment type 22.

- `rsbusMode` goes commissioning, startup, commissioning, normal. This takes about 30 seconds.
- The equipment definitions are published again.
- The controller does not reboot, its uptime keeps counting.
- The result is the same as pressing the button on the panel.

The use case that led to this command: after a power loss, the zoning controller reported its zone **Temp Reading Calibration** parameters as `enabled: false` and they were missing from the panel. Restarting the controller did not bring them back. The reset did, they were reported as `enabled: true` again when the equipment definitions were republished.

### Side effects

Comparing every parameter before and after the reset on that system showed:

- The zone **Temp Reading Calibration** parameters of the zoning controller returned to 0.
- **Balance Point Control**, a parameter of the controller (equipment type 0), changed to Disabled, which also disables the high and low balance point parameters. Their stored values were kept.
- Nothing else changed, including the per zone CFM parameters.

### Not tested

- Any equipment type other than 22. The panel offers the same reset for other equipment, such as the furnace, air handler and heat pump, where it returns the installer settings of that equipment to factory defaults.
- `resetAll` set to `true`.
- Sending the command again with the same `et` when the controller has not restarted in between.
