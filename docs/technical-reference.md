# Fluval BLE technical reference

This document collects implementation details used for development, protocol
review, and issue diagnosis. FluvalConnect APK evidence is the source of truth
for product identity, channel layouts, native effects, schedule limits, and
controller commands.

## Product identity and capabilities

The advertised product ID selects the FluvalConnect model, physical channel
layout, spectrum profile, neutral emitter, manual-preset support, and native
effect catalogue. Bluetooth names are display data, not capability evidence.
The following table is the integration's complete APK-recognized light matrix.

| APK family | Product IDs | Spectrum profile | Channels | Neutral | Effects | Presets in the lamp | APK controller path |
|---|---|---|---:|---:|---:|---:|---|
| Current Reef-type | 385, 546, 547 | `reef_current` | 5 | 5 | 4 | 0 | FFF0/SPP |
| Current Plant | 386, 545, 548, 563 | `plant_current` | 5 | 4 | 4 | 0 | FFF0/SPP |
| AquaSky 3.0 | 532 | `aquasky_current` | 4 | 4 | 11 | 0 | FACEBD |
| Current RGBW | 564 | `aquasky_current` | 4 | 4 | 11 | 0 | FFF0/SPP |
| Legacy Reef | 289-294, 337, 536, 640 | `reef_legacy` | 5 | 5 | 0 | 4 | Classic |
| Legacy Plant | 305-311, 338, 373-377, 387-388, 537, 641, 29058 | `plant_legacy` | 5 | 4 | 0 | 4 | Classic |
| Legacy AquaSky/RGBW | 321-329, 336, 369-372, 384, 609, 29057 | `aquasky_legacy` | 4 | 4 | 11 | 4 | Classic |
| APK default-routed product | 281 | `reef_current` | 5 | 5 | 0 | 4 | Classic |

The channel orders are Pink, Cyan, Blue, Purple, Cold White for Reef;
Pink, Blue, Cold White, Pure White, Warm White for Plant; and Red, Green,
Blue, White for RGBW. Product 385 retains the APK's unusual current Reef-type
classification even though its older device name is A-Sky Aqua. Product 281
likewise retains the APK's default current Reef spectrum while remaining an
OLD/classic controller. Its active Manual, Auto and Pro screens use
the current product table, giving Pink, Cyan, Blue, Purple, Cold White. The
older product table is not the active screen route. Neither exception is
normalized from its display name.

If an advertisement has no APK-known product ID, the integration uses a
generic layout: brightness without colour, no effects, and channel sliders
named Channel 1, Channel 2 and so on. The sliders appear when a decoded
controller response has supplied the channel count: four or five on FACEBD and
FFF0/SPP lights. On a first-generation light only a five-channel report in Manual
mode supplies it; a four-channel report is not read. That response supplies
nothing else of the layout. No setting selects a fixture profile; one
saved by a version before 0.0.19 is still used.

See [APK colour-control evidence](apk-colour-evidence.md) for colour conversion
details.

## Controller transports

Product identity and BLE transport are separate. The table records the route
selected by FluvalConnect, while runtime transport selection comes from the
services exposed by the connected fixture. The integration supports
legacy encrypted controllers, AquaSky 3.0/FACEBD controllers, and FFF0/SPP
controllers using D1 command and D2 status CBOR frames.

FluvalConnect sends all three controller families through one command queue at
200 ms intervals. Its current-generation BLE writer splits long frames at the
negotiated ATT payload size and waits 5 ms between chunks. FFF0/SPP parameter
dumps may likewise span multiple notifications; the integration reassembles a
complete D2 CBOR value before updating fixture state or confirming a command.
The transport is therefore named `spp` in protocol-neutral diagnostics; the
former `plant_pro_spp` flag remains as a compatibility alias.

## Native schedules

Classic/OLD controllers accept 4–10 Professional schedule points. FACEBD and
FFF0/SPP controllers accept 4–12 points. Readback uses the detected product's
APK-defined channel order and width. Known limit: a stored Professional schedule
with fewer than four points is not read, so it cannot be replaced from Home
Assistant either. FluvalConnect does read one.

Auto schedules preserve FluvalConnect's midnight wrapping for sunrise and
sunset ramps. Four-channel product profiles read exactly four day
and night levels; five-channel profiles use five. Readback is accepted only
when its packet shape, channel width, point limits, times, ramps, and levels
fit the corresponding APK controller format.

FACEBD firmware 7 and later stores seven timed-effect windows; other lights
with weather effects store one, and lights without effects none. A weekday is assigned to no more than one window. The product ID selects either the 11-effect catalogue
or the four-effect subset. A classic Auto or Professional report carries one
effect slot; as in the app, a report without it means no timed effect is stored.

Writing whole schedules is experimental and comes from the app's code only.

| Schedule | Classic/OLD | FACEBD (CBOR keys) | FFF0/SPP (CBOR keys) |
|---|---|---|---|
| Auto | `68 07` | 114-118 | 8-12 |
| Professional | `68 10` | 120-122 | 13 |
| Timed effects | `68 11` | 123 | 15 |

A timed-effect window is six bytes: flags (bit 0 Sunday to bit 6 Saturday, bit 7
enabled), start hour and minute, end hour and minute, effect ID. Unused windows
are zero. Every write needs a fresh read before it and a matching read after it.
On FACEBD and FFF0/SPP, the Auto action sends every key; an edit in the card sends
only the keys whose value changes. A light that does not report its mode is not written.
Timed effects are also not written on a FACEBD light that does not report its
firmware, or that holds more windows than its reported firmware stores.

The built-in schedules under **Export** are the app's factory schedules for the
light's spectrum profile. Schedules kept with **Save as** are in Home Assistant's storage file
`fluvalble.schedules`, per product ID and channel count.

Preview is experimental and comes from the app's code only. FACEBD gets CBOR
`{119: 0}` and FFF0/SPP `{51: 0}` once, then `1439` to stop or `1440` at the
natural end. Classic controllers get `68 0B` with 16-bit levels in tenths of a
percent about every 100 ms, then `68 0C`. On such a first-generation light a lost
connection ends the preview. A current light plays the day by itself, so there a
lost connection does not end it.
A stop that did not reach the light is sent again with the next command. **Stop
preview** and the schedule actions report it; other commands only log it, so a
light can always be switched off. Over local MQTT a light does not confirm the
stop, so the action sends it every time: use **Stop preview** again if the light
plays on.

FACEBD daylight-saving state is reported through CBOR key `99`. Clock
synchronization sends the UTC offset of the time zone configured in Home
Assistant and the Unix time using keys `101` and `102`; it does not alter the fixture's daylight-saving flag or
apply another one-hour offset.

The sync runs on each new connection (over local MQTT, after the first state
read). A connection that stays up is synced again when Home Assistant's UTC
offset changes; this never opens a Bluetooth connection by itself.

## Manual presets P1-P4

FluvalConnect shows P1-P4 on every light. Controllers it routes as
`LightType.OLD` keep the four presets in the lamp; for current FACEBD and
FFF0/SPP controllers the app keeps them on the phone, and the integration keeps
them in Home Assistant storage, per config entry, next to the last Manual bank.

On classic controllers each scene applies the channel array returned in the
selected preset slot using the classic `6804` channel command, and **Save manual
preset** uses the APK's zero-based `6806` slot command, overwriting memory in the
physical fixture.

On current controllers saving reads a fresh Manual report first and is refused
while an effect runs. Recall sends the normal all-channel command. A slot that
was never saved has an unavailable scene (the app would send 100 % on every
channel). Stored presets are ignored if the MAC, product or channel layout no
longer matches, and are deleted with the config entry.

Both kinds need Manual mode to save and the light on to recall.

## Dashboard card

The card is one file, `custom_components/fluvalble/www/schedule-colours.js`,
with no build step and no dependency. The integration serves it at
`/fluvalble/schedule-colours.js` and has the frontend load it on every page, so
no dashboard resource is needed. The address the frontend gets ends in `?v=` and
the file's modification time: the file is served without a caching rule, and
under one fixed address a browser or the app could run an old copy for days
after an update. The time is read when Home Assistant starts: after copying in
a new card file, restart Home Assistant and then reload the page. A page that
is already open keeps the card it loaded until it is reloaded. Over HTTPS, Home
Assistant before 2026.11 answers the next page load from its own cache first,
so the old card can run for one more load. Where every file has the same fixed
time, in a Nix store for example, the address does not change with an update.
The file waits up to a minute for the frontend's `home-assistant` element
before it registers the card.

The same file changes two things outside the card itself, both through parts of
the frontend that Home Assistant does not document:

- It listens for the frontend's `hass-more-info` event. For a light of this
  integration, and for its App button, it opens the card in a dialog of its own
  and stops the standard popup. A request for another view of the popup, its
  history or settings for example, is left alone. **Standard view** sends the
  event again with a mark that lets it through. Nothing tells that dialog when
  the states change, so it looks ten times a second while it is open.
- It wraps the frontend's `callService`. A `button.press` whose first entity is
  an App button of this integration raises that same event in the page where
  the press was made, and is then passed on unchanged. The App button
  (`button.py`, translation key `app`) does nothing on the server.

If a later Home Assistant changes the event, a tap on a light opens the
standard popup as before, and a press of the App button still opens the card;
**Standard view** then closes the card and opens nothing. If it changes
`callService`, a press of the App button does nothing, and a tap on a light
still opens the card.

Every request to the light locks the other controls until the answer is there.
The pressed tab, preset, power button or weather effect is shown from the press
on and put back when the light refuses. After the answer to a dial change, a
preset recall, a power press or a weather press, the card stays locked for up
to half a second more, until Home Assistant's new states are there, because
they can arrive just after the answer. The buttons on the card dim only when a
wait lasts longer than a second, or while a preview runs, which also locks
them, except **Stop** and Reload. The tabs are locked too, but never dim.

With no channel selected, the dial on the card sends every channel in
proportion to the whole; with one selected it sends that channel alone. The
dials in the schedule dialogs send nothing themselves and keep their mix only
while the dialog is open. Low levels round small channels to 0, so the card
keeps the mix from before the turn and uses it again while the light still has
the levels the dial sent. The mix is kept in the page only, per config entry.
It is not used while the light shows other levels, and counts again if the
light comes back to exactly the levels the dial sent. A channel that Home
Assistant does not report is left out of what the dial sends. Two cases differ:
a selected channel is sent even when it is not reported, and when no reported
channel is lit and there is no mix, the dial sets every channel to the same
level, the unreported ones too. A dial turned with the keyboard sends 0.6 s
after the last key, and at once on Enter or when the dial loses focus.

Left as they are on purpose:

- A message on the card is not taken back when the state changes elsewhere; it
  goes with the next press. A change of the mode is the exception: the card
  reads the schedule again and drops the message. An error stays, except "The
  light stayed in ... mode" when that is no longer true.
- A mouse press on a button within 0.6 s of an arrow key on the dial can be
  lost.
- While the popup of one light is open, a request to open another is ignored.
- A dashboard resource that names the card's plain address is not needed. It
  can bring an old copy of the card from the browser's cache into the popup.

### How the card is checked

`scripts/check_schedule_card_browser.py` loads the card file in a real browser
with a stand-in for Home Assistant and for the light; it contacts no Home
Assistant and no light. It takes `chromium` (the default), `firefox` or
`webkit`, and CI runs it in Chromium. On a bare Linux machine the browser needs
`playwright install --with-deps chromium`, as in CI. 83 copies of the card,
each with one behaviour broken on purpose, all fail the checks in Chromium.
The list does not cover every check. Among those without a broken copy are
registration, the card's editor, the layouts, most saves, sending a selected
channel alone, fast drags, the preview clock and other views of the popup. The
list is not in the repository.

On a real Fresh & Plant (307) light, in a desktop browser:

- With the card as it is now: the App tile in a room view opens the card, tabs
  change the mode, and the power button, the dial, turned with the keyboard,
  and a preset recall work, with no error in the browser.
- With the card before its last changes: a dialog opens and closes, and
  schedule saves are confirmed. The saves were made by the card's save
  function, not by a press on **Save** in a dialog.
- An uneven mix of 60/30/18/6/3 turned down to 0 and up to 100 % comes back as
  100/50/30/10/5. One channel set to 0 stays at 0 when the whole dial is turned
  up. A light that something else switched off is not turned up by the dial.
- Home Assistant alone answers in 10 ms or less. After a power press, a preset
  recall or a dial change the card adds 0.1 to 0.2 s of its own. The rest is
  the request through Home Assistant to the light and, for a key on the dial,
  the 0.6 s after the key.
- On a link recorded at 18.75 ms the power button answered in 0.2 to 0.3 s, a
  tab in 0.8 to 1.0 s, a preset in 0.9 to 1.1 s and a key step on the dial in
  1.6 to 1.9 s, the 0.6 s after the key included. Most earlier runs, with no
  interval recorded, were about as fast or faster: a tab from 0.4 s, a key
  step from 1.2 s. One power press took 1.4 s, and one whole run was slow, see
  the next point. A schedule save, timed with the card before its last changes
  and with no interval recorded, took 2 s, or 4 s when it was sent twice.
- In one run, with no interval recorded but most likely on a slow link, the
  same presses took 1.7 to 5 s; see [Link speed](#link-speed). The first
  command after the connection has closed takes longer: about 2 s more in one
  run, and 11 s in all in another, where the link started slow.
- After a power press the new state reaches the page before the answer, so the
  button does not flip back.

Not tried:

- The Home Assistant apps for Android and iOS since the App button's press was
  changed. Before that change a press opened nothing in the Android app.
- A save made by a press on **Save** in a dialog, and the preview started from
  the card.
- A drag on the dial, the percent prompt, saving a preset and **Save as**.
- Adding or deleting time points, the night shutoff, factory schedules and
  timed effects.
- A weather effect started from the card (that light has none).
- Any light other than this first-generation one.

## Bluetooth lifecycle and diagnostics

On load and reconnect, the integration asks Home Assistant for its best
connectable route across local adapters and ESPHome Bluetooth proxies. It uses
a fresh BLE client for each reconnect. The keep-alive interval is configurable
from 5 to 60 seconds (default 10) while connected; it is separate from the idle
connection window.

The connection mode decides when the link closes. **Disconnect when idle**
(default) closes it after an idle window of 30 to 600 seconds, 120 by default.
**Disconnect after use** closes it when the last queued operation has finished;
a running preview keeps it open. **Keep connected** never closes it and
reconnects when it drops. FFF0/SPP fixtures permit one BLE central at a time:
before using Fluval Connect let the link close, and in **Keep connected** choose
another mode first.

A read waits up to 2 s for the light's answer. The first read of a new connection
waits up to 5 s and is tried at most twice. On first-generation lights Home Assistant
waits 1.5 s after each schedule packet.

Reachable is on while a GATT session is open. Otherwise it follows Home
Assistant's Bluetooth presence tracking for connectable routes. Only where Home
Assistant does not offer that does it stay on for five minutes after an
advertisement, successful connection, or successful command. While connected,
signal strength represents the latest advertisement from the scanner selected
for GATT. On connecting, its time (attribute `last_updated`) becomes unknown,
because Home Assistant supplies no receive time with that cached reading; when
that scanner has no reading, the value is removed too. A new advertisement heard
by that scanner sets the time again, and Fluval controllers normally stop advertising during an
active session. Advertisements from other scanners do not replace the value.

Source exposes only the friendly name of the adapter or proxy confirmed by
Home Assistant's connected GATT client. Product profile, connection and command
state, and schedule evidence remain available in redacted diagnostics.
Identifying addresses and names are removed from that downloadable report.

Complete commands are serialized per fixture so multi-packet operations retain
their APK-defined order when different Home Assistant entities or actions are
called concurrently. Long channel transitions release the transaction between
frames, allowing a newer explicit command to stop the remaining transition
without interleaving packet sequences.

An accepted GATT write is not reported as fixture-confirmed state. FACEBD and
FFF0/SPP commands whose written keys are observable use exact typed state
readback; commands without an observable state key remain explicitly
unverified. A write that raises an error is tried once more after 0.3 s. On
first-generation lights two writes are also repeated after they went out without
an error: a schedule, up to five sends in all, while the light still reports
exactly the schedule it had before; and a mode selection, once, when the light
then reports another mode.

### Link speed

How long a command takes follows the connection interval of the Bluetooth link.
Measured on a Fresh & Plant (307) light from a Raspberry Pi's own adapter, with
Home Assistant 2026.11 in a container:

- At an interval of 18.75 ms a power command through Home Assistant answered in
  0.06 to 0.22 s over five minutes on one connection, and the light asked for
  no other interval in that time. Connecting first added about 2 s in that
  run.
- One recorded connection began at 198.75 ms. A read from the light took 0.8 s
  there. Five seconds after the connect the light asked for 10 to 20 ms, and
  the change took four more seconds, so the first command was answered after
  11 s. From then on commands were as fast as above.
- Earlier, in a run of about 40 s, presses on the card took 1.7 to 5 s. In
  debug lines taken half a minute later, five of six exchanges with the light
  took 1.2 s and one took 0.4 s. There is no Bluetooth recording of that minute
  and a half, so the interval is not known, nor why the exchanges stayed slow.
- After the light's request BlueZ made the next two recorded connections with
  10 to 20 ms from the start. What made it use 100 to 200 ms before is not
  known.

Home Assistant asks a local adapter for a fast interval itself before it
connects, through the BlueZ management socket. In a container without the
`NET_ADMIN` and `NET_RAW` capabilities it cannot, and logs "Missing required
permissions for Bluetooth management" when it starts. The measurements above,
the fast ones and the slow ones, are from such a container, so the missing
capabilities are not shown to be the cause. Not tried: the same light with the
capabilities added.
