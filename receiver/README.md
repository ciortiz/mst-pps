# Signal receiver operator guide

## What happens when I start the receiver?

Check the title. [TEST] uses simulated status and local files. It makes
no instrument connections or MST tree writes. Live startup waits for
PLC data and the end of any charging lockout, then programs zero demand
on both channels using the PPS settings. Start the receiver
before the first waveform publication. It treats the file already present
at startup as its baseline.

Wait for "Awaiting data..." and an unlit indicator. Check the displayed shot
number and machine state. The receiver polls for new data every 2.5 s.
If a waveform was published before startup, request a fresh publication.

## How do I review and upload waveforms?

1. Wait for "Waveforms available." A blinking yellow light signals candidates
are ready. Solid curves show the last confirmed demand. Dashed curves
show different candidate waveforms. Read BT on the left axis and BP on
the right, both in primary kA.

2. Check both channels and the time window. View -> Zoom lets you enter
two times in either order. Each rounds to 0.1 ms when you leave the
entry. Use distinct times after rounding. Choose Done to apply or Reset
and then Done to restore -14 to 106 ms. Zoom only affects the display.

3. Choose Commit to upload both channels. Wait for "Upload complete!"
and a steady green light. Check that the displayed demand is the one you
intended. The status reflects instrument command responses. It cannot
verify the physical output or detect changes made at the front panel.

The light beside Commit blinks green quickly during upload. Red means
programming is locked or demand is unconfirmed. Read the adjacent label
to distinguish these states.

## Where can I review errors?

The scrollable log below MST Status retains errors until the receiver closes.
MDSplus failures appear here with a timestamp, shot and exception details
instead of opening a dialog. Scroll up to examine earlier messages. Scroll
back to the bottom to follow new errors. Check the log before closing.

## Why is Commit locked?

Commit is unavailable during an upload, without a working PLC broadcast,
or during the final 15 s of charging. Check the status panel. Wait for
valid status and an available candidate before trying again. Reset
Generator is disabled during lockout, programming and shutdown.

## How do I restore the PPS settings?

Use Tools -> Reset Generator outside the lockout. Wait for the reset
dialog to close. This programs zero demand and restores the channel,
trigger and output settings. Routine uploads assume these settings have
been retained. After front-panel changes or "Demand unconfirmed", check
the instrument and use Reset Generator.

A successful reset clears pending candidates. Wait for "Awaiting data..."
and request a fresh publication from the generator, even if you want to
reuse the same waveforms.

## What happens after a shot?

In live mode the receiver records the shot number during charging and
freezes the confirmed demand when charging ends. The receiver needs a
different positive shot number from LabVIEW to confirm the shot. It
writes the frozen demand once the shot is confirmed and at least 15 s
have elapsed since charging ended.

If the listener drops out before confirmation, the receiver skips that
shot. Reconnecting does not restore it. Once confirmed, the shot remains
queued even if the listener drops out or another charge begins. Writes
already in progress continue.

MDSplus receives the interpolated BT and BP primary demands in A on a
time axis in s. These are requested currents before voltage conversion
and quantisation. If a write fails, note the shot number and check both
MST_CONTROL nodes, BTPPS_DEMAND_INTERP and BPPPS_DEMAND_INTERP. The two
writes are independent and the receiver does not retry automatically.

## How do I finish a run?

Choose File -> Exit or close the window and confirm. Leave the receiver
running while it finishes any active upload, programs zero demand and
waits for pending shot checks and writes. A known lockout delays zeroing.
If PLC data are unavailable or zeroing fails, Cancel keeps the receiver
open. Check the listener and instrument, then choose Exit again to retry.

If shutdown stalls, choose Exit again to see the shutdown options.
Quit anyway ends the process immediately. It can leave the generator
active and discard pending shot records. After a forced shutdown or
power loss, check the instrument and shot records before resuming.
