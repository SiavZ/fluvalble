<p align="center">
  <img src="images/logo.png" alt="Fluval BLE: aquarium LED lighting for Home Assistant" width="760"/>
</p>

<p align="center">
  <a href="https://github.com/MrMooreUK/fluvalble/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/MrMooreUK/fluvalble/ci.yml?branch=main&style=for-the-badge&label=CI"></a>
  <a href="https://github.com/MrMooreUK/fluvalble/releases"><img alt="Release" src="https://img.shields.io/github/v/release/MrMooreUK/fluvalble?style=for-the-badge&label=release"></a>
  <a href="https://github.com/MrMooreUK/fluvalble/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/badge/license-Apache%202.0-blue?style=for-the-badge"></a>
</p>

<p align="center">
  <strong>Premium local control for Fluval aquarium LED lights in Home Assistant.</strong><br/>
  Everyday control over local Bluetooth. Edit saved schedule times and colours.
</p>

---

## Why Fluval BLE?

Fluval BLE turns compatible Fluval aquarium lights into first-class Home Assistant devices. Control power, colour, brightness, lighting modes, and connection health directly from your dashboard while keeping every command local over Bluetooth Low Energy.

---

## Features

| Feature | Description |
|--------|-------------|
| **Local-first control** | Talk directly to the LED fixture over BLE; no internet, cloud account, or app login required. |
| **Native light control** | Use Home Assistant's standard light card for power, brightness, colour, and supported controller-native effects. Product-specific FluvalConnect data translates the colour picker to the fixture's physical channels. |
| **Exact channel controls** | Adjust every physical emitter with the same 0–100% channel layout and product-specific labels used by FluvalConnect. These sliders remain the authoritative control for exact spectrum tuning. |
| **Native effects** | Use the light card to select the weather and lighting effects supported by the detected fixture. Turning off an active classic weather effect clears its manual channels before powering off, so the effect is not retained for the next On. The next plain On from Home Assistant brings back the mix used before the effect; an On from the Fluval app does not. |
| **Native fixture schedules** | Read back, edit and (experimental) replace the Auto, Professional and timed-effect schedules saved on the fixture. The fixture runs them independently of Home Assistant. |
| **Scheduled on/off indication** | Classic lights show expected Auto/Pro on/off state from the fixture's read-back schedule and synchronized clock, marked as assumed state. No lighting commands are sent to update the display. |
| **Daylight-saving control** | FACEBD fixtures expose their onboard daylight-saving setting as a configuration switch, including when the transport is identified after setup. |
| **Mode** | Select **Manual**, **Automatic**, or **Professional** from a dropdown. Setting a colour automatically switches the fixture to Manual mode. |
| **Reachability** | Shows whether the fixture was seen recently over BLE instead of treating an expected idle GATT disconnect as a failure. |
| **Auto-discovery** | Home Assistant detects nearby Fluval lights and prompts you to add them—no manual searching required. |
| **Bluetooth routing** | Works with local Bluetooth adapters and ESP32 boards running ESPHome Bluetooth Proxy. Home Assistant automatically selects the best connectable route on each connection. |

Entities are created per device around one native colour light, with exact physical-channel sliders, mode, and connection status alongside it. Everything updates from the device when it sends state, so the UI stays in sync.

While a fixture's identity is unresolved, a provisional channel layout does not
delete existing channel entities or their customizations. A channel outside that
layout is unavailable until it is reported again. Obsolete channel records are
only cleaned up when a recognized product establishes the physical layout.

---

## Supported devices

The integration recognizes the light catalogue defined by the current FluvalConnect APK, including:

- **Aquasky 2.0 and 3.0** (4-channel RGBW)
- **Plant 3.0, Plant 4.0, Plant Nano 4.0, and Plant PRO** (5 channels)
- **Marine/Reef 3.0, Reef 4.0, and Reef Nano 4.0** (5 channels); the **A-Sky Aqua 1025 mm** is handled as a Reef 4.0 light, as in FluvalConnect
- **Siena 2.0 and Roma & Shaker 2.0**
- First-generation **Wing Nano, Roma, Vicenza, Venezia, A-Sky Aqua 679 mm, and Plant Aqua** fixtures

Information advertised by the light selects its FluvalConnect model, channel
layout, and available effects. An unidentified light uses a generic layout
until its fixture profile can be confirmed. See the
[technical reference](docs/technical-reference.md) for product and protocol
details.

---

## Requirements

- **Home Assistant 2024.1.0** or later with a working **Bluetooth** stack. This can be a local adapter or an ESP32 board running ESPHome Bluetooth Proxy.
- The Fluval light must be in range and powered on so it advertises over BLE.
- Your HA host (or the machine running the Bluetooth proxy) must be able to see the light in BLE scans.

No adapter selection is required in this integration. It asks Home Assistant for
the best currently connectable route, allowing HA to use or switch between a
local adapter and ESPHome Bluetooth proxies as signal and availability change.

---

## Installation

This fork holds work that upstream does not have: everything under **Unreleased**
in the [changelog](CHANGELOG.md). Option A installs the upstream release without
it; use Option B for this fork's version.

### Option A: Home Assistant Marketplace (recommended)

[![Open Fluval Aquarium LED in your Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=MrMooreUK&repository=fluvalble&category=integration)

On Home Assistant 2026.11 or newer, open **Settings → Marketplace**.

1. Search for **Fluval Aquarium LED** and select the listing from **MrMooreUK/fluvalble**.
2. Install it, then restart Home Assistant if prompted.

The integration is in the default catalog, so there is no custom repository to add.
On older Home Assistant versions, find the same listing in [HACS](https://hacs.xyz/) instead.

### Option B: Manual

1. Download or clone this repo.
2. Copy the `custom_components/fluvalble` folder into your Home Assistant `custom_components` directory so you have:
   ```text
   config/
   └── custom_components/
       └── fluvalble/
           ├── __init__.py
           ├── manifest.json
           ├── config_flow.py
           ├── ...
   ```
3. Restart Home Assistant.

---

## Configuration

### Automatic (recommended)

When Home Assistant detects a Fluval light advertising over BLE, it will show a notification in **Settings → Devices & services** prompting you to set it up. Click **Configure**, confirm the device name, and the integration is ready.

### Manual

1. Go to **Settings** → **Devices & services** → **Add integration**.
2. Search for **Fluval Aquarium LED** (or **Fluval BLE**).
3. **Select your light** from the dropdown. The list contains advertisements whose product ID is present in FluvalConnect's light catalogue. Ensure the light is **on** and in range before adding.
   - If your light appears: choose it and submit. The integration creates one device with a primary light entity, exact channel sliders, mode select, preset scenes, identify, clock-sync, restore and App buttons, connection status, and diagnostic sensors.
   - If it's not in the list: choose **"My device isn't in the list — enter MAC address manually"**, then enter the MAC (e.g. `AA:BB:CC:DD:EE:FF`). You can find the MAC in your phone's Bluetooth settings or the Fluval app. Home Assistant accepts the address only after it has heard a recognized Fluval advertisement from it; a light it has never heard cannot be added this way. When no new light is found and Home Assistant's MQTT integration is not set up, that form opens at once.
4. After setup, the light and supporting entities appear when Home Assistant receives the fixture's next advertisement. If they do not, see [Troubleshooting](#troubleshooting) below.

No cloud account or app login is needed; the integration talks directly to the light over BLE.
When the product is identified, the device page uses FluvalConnect's model name
and channel layout; there is no setting for the layout. The firmware version
also appears in standard device information when the fixture reports it.

Redacted diagnostics can be downloaded from the integration or device page in
Home Assistant. The report retains protocol, profile, connection, command, and
schedule evidence while removing Bluetooth addresses, names, manufacturer and
service payloads, paths, and registry identifiers. Creating the report does not
disconnect, scan for, reconnect to, or send commands to the light.

### Native local Wi-Fi (experimental)

First set up Home Assistant's MQTT integration with your local broker. Without
it, **Configure** shows only the Bluetooth options, and **Add integration** does
not offer local Wi-Fi.

For first-time setup, use **Configure → Fixture connection → Set up Local Wi-Fi
over Bluetooth** on the existing Bluetooth entry. Home Assistant can use an
active ESPHome proxy; a standalone provisioning script is not required.
A ":" or a non-ASCII character in the network name or password is refused here,
although FluvalConnect lets you type it. So are a ";", a network name over 32
characters and a password over 63.

AquaSky 3.0 product **532** can also use its own Wi-Fi through your local MQTT
broker, without a BLE bridge or vendor-cloud relay. The integration implements the
protocol recovered from FluvalConnect and official product-532 v10 firmware;
physical provisioning, reboot recovery and WAN-blocked operation still require
validation on that fixture. This is not Wi-Fi support for legacy Plant 3.0.

For an existing AquaSky 3, open **Configure → Fixture connection**, select
**Local Wi-Fi (MQTT, experimental)**, and enter its **Wi-Fi** MAC address. Configure Home Assistant's
MQTT integration and deliberately provision the fixture to that same broker
first. Selecting the option alone does not reconfigure the fixture. The existing
device, entity IDs, Manual storage and schedules remain attached to the same
entry. Switch back to **Bluetooth** in the same place. Broker details stay saved
in the fixture until explicitly changed; switching HA back does not restore the
vendor cloud connection.

For a new device, select **AquaSky 3 — native local Wi-Fi (experimental)** during setup. Both
addresses are required: Bluetooth for stable identity and Wi-Fi for its native
MQTT topic. Do not add an existing BLE fixture a second time.

The light, exact channel sliders, modes and hardware schedule editor use the
existing APK-backed commands. MQTT status is refreshed every 30 seconds; broker
availability alone is never treated as proof that the fixture is online. This
transport has no Bluetooth signal-strength or proxy-source reading. Existing
Bluetooth diagnostic rows are integration-disabled while using MQTT and restored
when switching back, without deleting user customizations.

See [native Wi-Fi setup and protocol evidence](docs/native-local-mqtt.md) for
explicit provisioning, security considerations and the hardware test checklist.

### Scheduled on/off indication

In **Automatic** or **Professional** mode, classic Bluetooth lights (including
Plant 3.0) return their schedule rather than live LED output. The light entity
therefore follows that schedule for its expected on/off indication, updating
locally every 30 seconds. Home Assistant marks it as **assumed state**, with
`state_source: fixture_schedule`; it is not physical confirmation of illumination.
The fixture still runs its own schedule independently of Home Assistant.
Plain on/off commands preserve classic Auto/Pro mode; explicit colour or
brightness adjustments remain manual controls.

Manual colour and brightness are not displayed as though they were current
scheduled output. The existing colour/channel controls remain available for
manual adjustments. A successful explicit off command takes precedence over
the expected schedule until power is turned on or a mode is selected again.
Normal idle Bluetooth disconnections retain the read-back schedule and last
clock synchronization. Missing readback or clock initialization,
or an active timed-weather window cannot provide this static output estimate.
Enabling a weather schedule does not disable reporting outside its time window
and selected weekdays. Selecting a mode refreshes its schedule and weather
settings together, including automatic returns from manual adjustments.
Successful mode selection releases an earlier Off override.
Power loss or changes made outside Home Assistant can also make an
estimate inaccurate until the integration reconnects and reads the fixture again.
Newer transport families retain their existing device-reported behaviour.

### Integration options

Open the integration's **Configure** dialog to adjust its BLE connection behavior.
Choose a **Bluetooth connection mode**:

- **Disconnect when idle** (default): keep the link warm for 30–600 seconds,
  default 120, after the last command.
- **Disconnect after use**: release Bluetooth after the last queued Home Assistant
  operation and its readback finish. Home Assistant connects on demand.
- **Keep connected**: keep the link open and reconnect if it drops. Fluval Connect
  may be unable to connect while Home Assistant holds the link.

The **Keep-alive interval** accepts `5`–`60` seconds, default `10`. It controls
how often Home Assistant reads from a fixture while the active connection window
is open. Lower values can improve link responsiveness at the cost of more BLE
traffic; it does not extend the active connection window.

Configure shows the detected model or product ID. The channel layout is selected
automatically. For manual Bluetooth setup, Home Assistant must first hear a
recognized Fluval advertisement from the address you enter.

The optional **Restore previous mode after channels reach zero** setting keeps
exact channel-slider adjustments in Manual mode while any channel remains above
zero. When every channel reaches zero, the fixture turns off immediately; after
three seconds without another channel, power, or mode command, it returns to the
Auto or Professional mode that was active before the adjustment. The setting is
off by default because restoring a hardware-scheduled mode can turn the fixture
back on according to its stored schedule.

Some fixtures accept only one Bluetooth controller at a time, so let Home
Assistant release its connection before connecting with Fluval Connect. With
**Disconnect when idle**, send no commands for the set time. With **Disconnect
after use** the connection is released after each operation. With **Keep
connected**, choose another connection mode first.

---

## Native fixture schedules

### Edit saved schedule times and colours

Add the **Fluval light** card from the dashboard card picker and choose the light
in its visual configuration. The integration registers the card itself; no resource
URL or YAML is needed. The card is laid out and coloured like the light screen of
the FluvalConnect app, with its own drawings, and besides the schedules it also has
manual control. A card added earlier as **Fluval schedule colours** becomes this
card by itself.

The same screen also opens when you tap the light entity anywhere in Home
Assistant, in place of the standard light popup, and when you tap or press the
**App** button that each light has among its controls, for example in the view
of its room. **Standard view** at its bottom opens the standard popup of the
light with history and settings. This relies on parts of the frontend that Home
Assistant does not document; if a later version changes them, a tap on the
light may open the standard popup again, or a press of the App button may do
nothing. The App button sends
nothing to the light: a press opens the screen only in the browser or app where
it was made, so pressing it from an automation does nothing. After the update
that brings the App button, reload the page or close and reopen the app; until
then the button does nothing. If it still does nothing, reload once more.

A press shows at once: a tab, a preset, the power button or a weather effect
changes before the light has answered, and the card puts it back and says why
when the light refuses. The other controls stay locked until the answer is
there. Over Bluetooth that usually takes between a quarter of a second and a
little over a second; saving a schedule takes longer, and so does the first
press after a few minutes without one, because Home Assistant has to connect to
the light again. On a slow Bluetooth link a press took two to five seconds in
one test; see [Troubleshooting](#troubleshooting). The buttons on the card
itself dim only when the answer takes longer than a second. In a dialog that is
saving, and while a preview runs, they dim at once.

The three tabs are the light's modes. The card shows the mode the light is in, and
**pressing a tab changes the mode of the light**.

| Tab | What you can do |
|---|---|
| **Man** | Turn the dial to make the whole light brighter or dimmer; the colour mix stays, because every channel moves in proportion. A low level rounds small channels away, so the card remembers the mix and brings it back when you turn the dial up again, also from 0, where the light switches off. It uses the mix only while the light still has the levels the dial set, and forgets it when the page is reloaded. Press a coloured dot first to set one channel. Press the percentage to type a number. The round button switches the light on and off. **P1**-**P4** load a preset; hold one, or use **Save to P1–P4…**, to save the current light there. Lights with weather effects show them below; press the running one to stop it. |
| **Auto** | See the day as a graph. Press **Day light** or **Night light** to set the levels, **Sunrise** or **Sunset** to set the times, and **Sleep** to switch the light off at night. Some first-generation lights cannot store a night shutoff; the card then shows no **Sleep**. |
| **Pro** | See the graph and the time points. Press a time point to change it and hold it to delete it; the pencil lists all points with delete buttons and the plus adds one. |

The row below the Auto and Pro graphs has:

- **Export**: put one of the three built-in schedules for the light's family, or
  one you kept, on the light.
- **Save as**: keep the light's present schedule in Home Assistant under a name. It is
  offered for every light of the same product. Delete it under **Export**.
- **Preview**: run through the schedule stored on the light in about 43 seconds; see
  [Preview](#preview-experimental).
- **Dynamic**: weather effects at set times and weekdays, on lights that store them.

**Save** in a dialog writes that one change to the light at once and checks that the
light stored it; **Cancel** or Escape changes nothing. If the light refuses, the card
keeps showing the old value and says why. If the light does not confirm a write, the
card shows what the light has stored, and reads the light again when it got no answer;
when that read fails too it says that the change may be stored and asks for **Reload**.
If the light had another schedule than the card showed, nothing is written and the
card shows the light's.
Sunrise and sunset must not touch or overlap and can last at most four hours each,
**Sleep** must be after sunset and before sunrise, and two
time points cannot share a time. Times follow the light's local clock.

Changing a schedule, and keeping or deleting a profile under **Save as** and
**Export**, requires a Home Assistant administrator; the Auto and Pro tabs say so to
anyone else. The Man tab, the tabs themselves and the preview do not. Opening the card uses what Home Assistant already
knows and does not connect over Bluetooth. The round arrow at the top reads the light
again. A first-generation light only reports the schedule of the mode it is in.

The card is always dark, like the app. A theme can change its colours with variables
such as `fluval-page` or `fluval-accent`; all names are at the top of
`custom_components/fluvalble/www/schedule-colours.js`. The popup that opens from a
light entity keeps the colours of its frame and of its **Standard view** and
**Close** buttons.

Adding or deleting time points, switching the night shutoff on or off, factory
schedules and timed effects follow the app's code and have not been tried on a real
light.

The device's channel sliders represent the Manual channel values last set or
reported, not measured live output from an Auto/Pro programme. These remain separate
from the schedule's Day/Night levels and Professional points, as in the app.
Editing a channel slider switches the fixture to Manual mode; simply viewing
the card does not.

After a successful HA Manual-channel change, the integration saves the complete
bank only when fresh fixture readback confirms it. **Restore last Manual
settings** explicitly reapplies that bank using the native Manual commands.
Restore checks the fixture's current mode before applying the bank. It only
works in Manual mode and never changes the mode or stops an Auto/Pro programme.
Switch the fixture to Manual first if needed. It turns
the light on when it is off. A change that sets every channel to 0 is not saved;
the bank from before it is kept. The button is unavailable until
a confirmed bank has been saved.

Saved settings survive reloads and restarts, separately from the current
slider values. Physical-button changes, Auto/Pro reports, failed writes and
intermediate fade steps do not overwrite them. There is no automatic restore
on a button press or reconnect, and no schedule is rewritten. Deleting the
integration entry removes its saved bank and, on newer lights, the presets
P1-P4. Schedules kept with **Save as** stay.

For fixtures identified after connecting, channel controls appear once their
physical layout is known; obsolete extra channel controls are cleaned up.
Clock synchronization and scheduled-state reporting use Home Assistant's
configured timezone, including when the container uses a different timezone.

The fixture selector uses the Home Assistant device name and area, with the
product model as a fallback instead of a Bluetooth address. Rename devices in
Home Assistant to distinguish similar fixtures.

### Write whole schedules (experimental)

Three actions also replace a schedule stored on the light, as the FluvalConnect app
does:

| Action | Replaces | Mode to select first |
|---|---|---|
| `fluvalble.set_native_auto_schedule` | Sunrise, sunset, night shutoff, day and night levels | Automatic |
| `fluvalble.set_native_pro_schedule` | All Professional timepoints: 4 to 12, or 4 to 10 on first-generation lights | Professional |
| `fluvalble.set_native_effect_schedule` | All timed effects: up to seven, or one, depending on the light and its firmware | Automatic or Professional |

```yaml
action: fluvalble.set_native_effect_schedule
data:
  device_id: YOUR_DEVICE_ID
  windows:
    - start: "20:00"
      end: "20:30"
      effect: Sun and lightning
      weekdays: [monday, wednesday]
```

Write times in quotes. The actions never change the light's mode; in the wrong
mode they stop with a message. Each write is read back from the light, and the
action fails if the light does not confirm it. When a user runs them, that user
must be an administrator; automations may run them too. An empty list of timed
effects removes them all; a light that stores only one keeps it, switched off.
This follows the app's code and has not been tried on a real light.

### Preview (experimental)

The action **Preview the light's schedule** (`fluvalble.preview_native_schedule`)
shows the stored Auto or Professional day on the light in about 43 seconds. The
light must be in Automatic or Professional mode, and stays in that mode.
**Stop preview** (`fluvalble.stop_preview`) or any other command ends it.
First-generation lights get their levels from Home Assistant, so the Bluetooth
link stays open until the preview ends. This follows the FluvalConnect app's
code and has not been tried on a real light.

Select Auto or Professional to run the corresponding saved hardware schedule.

See [hardware schedules](docs/hardware-schedules.md) for the programming workflow.

Under **Developer tools → Actions**, the integration provides exact channel
control, manual preset recall/save, schedule writing and schedule preview.

The `fluvalble.set_channels` action uses neutral `channel_1` through
`channel_5` field names because the physical emitter assigned to each position
depends on the product family. The device's Number entities show the exact APK
label and are the clearest way to make individual adjustments.

The optional `transition` fades to the new levels over 0 to 86400 seconds
(default 0), in equal steps at most `step_seconds` apart (1 to 3600, default 30). Each step is
sent at its end, so a `transition` no longer than `step_seconds` changes the
light once, at the end; set a small `step_seconds` for a short fade. A newer
command to the light stops the fade.

Lights expose four manual presets as **Manual preset P1** through **P4** scene
entities. First-generation lights keep them in the lamp; newer lights keep them
in Home Assistant, per light. Save one with the **Save manual preset** action
while in Manual mode; activating the scene recalls it. A scene is unavailable
while the light is off. On newer lights it is also unavailable until its slot
has been saved. First-generation lights always report all four slots; there the
scenes are unavailable after a restart of Home Assistant or a reload of the
integration, until the light has reported in Manual mode. These lights report
their power only in Manual mode too: in Automatic or Professional mode a scene
goes by the power last reported in Manual mode or last set from Home Assistant,
not by the schedule. With **Disconnect after use**, Home Assistant does not
connect at start, so the scenes of a newer light are unavailable too until Home
Assistant first connects and the light reports that it is on.

Supported fixtures also expose their onboard daylight-saving setting. See the
[technical reference](docs/technical-reference.md) for controller limits,
readback behavior, and protocol details.

---

## Entities

After setup you'll see one device with entities like:

| Entity | Display name | Purpose |
|--------|-------------|---------|
| **Light** | Light | Power, brightness, colour, and supported native effects. |
| **Numbers** | Product-specific channel names | Exact 0–100% control of each physical emitter: Red / Green / Blue / White for AquaSky, or the five APK-defined Plant or Marine channels. |
| **Select** | Mode | Manual / Automatic / Professional. |
| **Scenes** | Manual preset P1–P4 | Recalls one saved manual preset (kept in the lamp on first-generation lights, in Home Assistant on newer ones). |
| **Button** | Identify | Runs the fixture's native FluvalConnect Find command so the physical light identifies itself. |
| **Button** | App | Opens the light's screen in the browser or app where it is pressed. Sends nothing to the light. |
| **Button** | Restore last Manual settings | Applies the last confirmed Manual levels again. Works only in Manual mode. |
| **Binary sensor** | Reachable | Home Assistant still hears the fixture on a connectable Bluetooth route, or an active GATT session exists. |
| **Sensors** | Signal strength / Source / Last seen | Bluetooth diagnostics. Last seen is the latest advertisement timestamp observed by Home Assistant; Source shows the active route's friendly name. |
| **Button** | Sync clock | Synchronizes the fixture's real-time clock with Home Assistant. The clock is also synced on each connection, and again on a live connection after a summer/winter time change. |
| **Switch** | Daylight saving time | Onboard setting available on supported AquaSky 3.0 fixtures. |

The channel sliders show the Manual levels last set or reported and match
FluvalConnect's manual controls. A first-generation light reports them only in
Manual mode; after a restart of Home Assistant or a reload of the integration
its sliders stay at 0 until it does. With **Disconnect after use**, the sliders
of a newer light stay at 0 too until Home Assistant first connects and the light
reports them. The standard light entity is a convenience layer: its colour
picker converts RGB requests through the detected product's APK spectrum data,
and its brightness control scales the current channel proportions. Moving a
channel slider immediately updates the light entity's best-fit displayed colour
and brightness, but that approximation is never written back to the fixture.

Home Assistant makes the entity IDs from the name of the device and the name of the entity; newer versions can also put the area of the device in front. The device starts with the light's Bluetooth name, or with the name you enter when you add it through local Wi-Fi. Look them up in **Settings → Devices & services → Fluval Aquarium LED → entities**. The examples below use `light.my_tank_light` and `binary_sensor.my_tank_reachable`.
If a light, mode, daylight-saving, Identify, or Sync clock command cannot reach
the fixture, Home Assistant reports the BLE failure directly in the action UI
and automation trace rather than showing an apparent success.

---

## Example automations

**Turn the tank light on at sunrise and off at sunset**

```yaml
- id: fluval_morning
  alias: "Tank light on at sunrise"
  trigger:
    - platform: sun
      event: sunrise
  action:
    - service: light.turn_on
      target:
        entity_id: light.my_tank_light

- id: fluval_evening
  alias: "Tank light off at sunset"
  trigger:
    - platform: sun
      event: sunset
  action:
    - service: light.turn_off
      target:
        entity_id: light.my_tank_light
```

**Set a dim blue colour when you're away**

```yaml
- id: fluval_away_dim
  alias: "Dim tank light when away"
  trigger:
    - platform: state
      entity_id:
        - person.you
      to: "not_home"
  action:
    - service: light.turn_on
      target:
        entity_id: light.my_tank_light
      data:
        brightness_pct: 35
        rgb_color: [0, 80, 255]
```

**Notify if the light becomes unreachable**

```yaml
- id: fluval_disconnect
  alias: "Tank light unreachable"
  trigger:
    - platform: state
      entity_id: binary_sensor.my_tank_reachable
      to: "off"
  action:
    - service: notify.mobile
      data:
        message: "Fluval tank light has not been seen recently."
```

Replace `light.my_tank_light`, `binary_sensor.my_tank_reachable`, `person.you` and `notify.mobile` with your own entity IDs and services.

---

## Troubleshooting

| Issue | What to try |
|-------|---------------------|
| **Integration not found** | Restart HA after installation. Ensure the `fluvalble` folder is directly under `custom_components`. |
| **No light or entities yet** | Ensure the fixture is powered and advertising, then wait for its next Bluetooth advertisement or reload the Fluval integration. The entry intentionally remains loaded while it waits; deleting and re-adding it is normally unnecessary. |
| **Cannot connect / no entities** | Confirm the light is on and in BLE range. Check that HA has Bluetooth enabled and that the adapter can see other BLE devices. Verify the MAC address (no typos, correct format AA:BB:CC:DD:EE:FF). |
| **My light isn't in the dropdown** | Switch the light on, close the Fluval app and bring the light into range of a Bluetooth adapter or proxy of Home Assistant, then open **Add integration** again. "My device isn't in the list" accepts a MAC only after Home Assistant has heard a recognized Fluval advertisement from that address. |
| **Lamp connected but doesn't respond to actions** | Try the Fluval app first to confirm the light works. If the app works but HA doesn't, open an issue with your model and HA logs. |
| **ESPHome proxy is online but commands are unreliable** | Check Source for the adapter or proxy that owns the active connection, then check that proxy's Wi-Fi signal and scan settings. The integration asks HA for the best connectable route on reconnect; no adapter needs to be disabled manually. |
| **Light entity doesn't turn the fixture on/off** | Confirm the detected model and Source, then reload the Fluval integration and retry. If the app currently owns the fixture's one Bluetooth connection, close the app and retry. |
| **Entities show "unavailable"** | Over Bluetooth, Home Assistant has not heard the light since it started or since the integration was reloaded: check that the light is on and in range of an adapter or proxy. Once the light has been heard, its controls stay available when it goes away; **Reachable** turns off and a command fails with a message. A preset scene is also unavailable while the light is off, on newer lights until its slot has been saved, and on first-generation lights until the light has reported in Manual mode since the last restart or reload, and with **Disconnect after use** on any light until the first connection after a restart or reload; **Restore last Manual settings** is unavailable until a bank has been saved. An idle GATT disconnect is expected when a finite active connection window is configured. |
| **Every press takes several seconds** | The Bluetooth link to the light may be slow. This was seen for more than a minute with a local adapter; the reason is not known. Home Assistant in a container can ask a local adapter for a fast link only with the `NET_ADMIN` and `NET_RAW` capabilities; without them its log says "Missing required permissions for Bluetooth management" after a start. Links are often fast without them too, and adding them has not been tried with a Fluval light. They do not matter for an ESPHome proxy. |
| **Colour or mode doesn't update** | Confirm that the detected model under **Configure** is correct, then retry in Manual mode. |
| **Colour control doesn't change the light** | Confirm the fixture works in the Fluval app, select Manual mode, and retry. If it still fails, download diagnostics from the Fluval integration or device page and include the report with your model when opening an issue. |

If you have a different Fluval BLE model and the light or other controls don't behave as expected, open an issue with your model name and (if possible) a note on what works in the official app.

---

## How it works

The integration uses Home Assistant's Bluetooth support to connect through a
local adapter or ESPHome Bluetooth proxy. Its controller protocols are based on
FluvalConnect and community reverse-engineering work, including the
[Fluval Plant 3.0 BLE protocol](https://www.plantedtank.net/threads/reverse-engineering-the-fluval-plant-3.0-ble-protocol.1325539/).
No data is sent to Fluval or any third party.

Detailed product, protocol, schedule, and connection behavior is documented in
the [technical reference](docs/technical-reference.md). Colour conversion is
documented separately in
[APK colour-control evidence](docs/apk-colour-evidence.md).

**BLE connection lifecycle:**

- Home Assistant selects the best connectable local adapter or ESPHome proxy on each connection.
- Connections release after the idle window, directly after use, or not at all, as set under **Bluetooth connection mode**.
- Reachable follows Home Assistant's Bluetooth presence tracking and stays on through idle GATT disconnects while the fixture still advertises.
- Signal strength and Last seen retain their entity IDs and history; Source shows the active route's friendly name.

---

## Credits & license

- Original integration structure and BLE work by [@mrzottel](https://github.com/mrzottel).
- Project maintenance and Home Assistant integration development by [@MrMooreUK](https://github.com/MrMooreUK).
- AquaSky 3 schedule-card work and ESPHome Bluetooth Proxy improvements by [@atomicalsoftwares](https://github.com/atomicalsoftwares).
- APK-backed product profiles, native controls, effects, schedules, and diagnostics contributed by [@Wheemer](https://github.com/Wheemer).
- Plant PRO Bluetooth protocol research and hardware validation by [@cryystyy](https://github.com/cryystyy/fluval-plant-pro-4-homeassistant), used under the MIT License.
- Community protocol research shared in the [Fluval Plant 3.0 BLE protocol discussion](https://www.plantedtank.net/threads/reverse-engineering-the-fluval-plant-3.0-ble-protocol.1325539/) and by the project's [contributors](https://github.com/MrMooreUK/fluvalble/graphs/contributors).
- Licensed under the **Apache License 2.0**. See [LICENSE](LICENSE) in this repo.

---

**Enjoy your smarter aquarium lighting.**

*This README is the integration's main documentation and is kept up to date with each release in this repo.*
