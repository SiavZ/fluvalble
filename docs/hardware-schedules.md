# Hardware schedules

The light stores and runs its Auto, Professional and timed-effect schedules
independently of Home Assistant. Program them with Fluval Connect, with the
[dashboard card](../README.md#edit-saved-schedule-times-and-colours), or with the
experimental [Home Assistant actions](../README.md#write-whole-schedules-experimental).

## Program a schedule with Fluval Connect

1. Let Home Assistant release its Bluetooth connection. With **Disconnect when
   idle**, send no commands for the set time (30 to 600 seconds, default 120).
   With **Disconnect after use** it is released after each operation. With
   **Keep connected**, first choose another **Bluetooth connection mode** under
   **Configure**.
2. Open Fluval Connect, select the fixture, and edit and save its schedule.
3. Disconnect Fluval Connect when finished so Home Assistant can reconnect.
4. Select Automatic or Professional in Home Assistant to use the corresponding
   schedule saved on the fixture.

## Everyday Home Assistant control

Use the standard light entity for power, brightness, colour and supported
native effects. Physical channel sliders provide exact emitter control.
Mode selection, manual presets and fixture schedule readback are also available.

Under **Developer tools → Actions**, use `fluvalble.set_channels`,
`fluvalble.recall_manual_preset`, and `fluvalble.save_manual_preset` for
channel and preset operations. Ordinary Home Assistant light automations work
alongside these controls.

Classic fixtures expose expected scheduled on/off state rather than measured
illumination. See [scheduled-state reporting](scheduled-state-evidence.md)
for the evidence and limitations.
