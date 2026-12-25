# Signal receiver operator guide

## What happens when I start the receiver?

Check the title. [TEST] uses simulated status and local files. It makes
no instrument connections or MST tree writes. Live startup programs
zero demand on both channels using the PPS settings. Start the receiver
before the first waveform publication. It treats the file already present
at startup as its baseline.

Wait for "Awaiting data..." and an empty bar. Check the displayed shot
number and machine state. The receiver polls for new data every 2.5 s.
If a waveform was published before startup, request a fresh publication.

## How do I review and upload waveforms?

1. Wait for "Waveforms available." The yellow bar indicates candidates
are ready. Solid curves show the last confirmed demand. Dashed curves
show different candidate waveforms. Read BT on the left axis and BP on
the right, both in primary kA.

2. Check both channels and the time window. View -> Zoom lets you enter
two times in ms. Choose Done to apply. Choose Reset and then Done to
restore -14 to 106 ms. Zoom only affects the display.

3. Choose Commit to upload both channels. Wait for "Upload complete!"
and a filled green bar. Check that the displayed demand is the one you
intended. The status reflects instrument command responses. It cannot
verify the physical output or detect changes made at the front panel.

## Why is Commit locked?

Commit is unavailable during an upload, without a working PLC broadcast,
or during the final 15 s of charging. Check the status panel. Wait for
valid status and an available candidate before trying again.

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
freezes the confirmed demand when charging ends. The first valid broadcast
at least 15 s later must carry a different positive shot number. An abort
with no number change, invalid status, a new charge during the wait or
unconfirmed demand prevents recording.

MDSplus receives the interpolated BT and BP primary demands in A on a
time axis in s. These are requested currents before voltage conversion
and quantisation. If a write fails, note the shot number and check both
MST_CONTROL nodes, BTPPS_DEMAND_INTERP and BPPPS_DEMAND_INTERP. The two
writes are independent and the receiver does not retry automatically.

## How do I finish a run?

Choose File -> Exit or close the window and confirm. Leave the receiver
running while it finishes any active upload, programs zero demand and
waits for pending shot checks and writes. A known lockout delays zeroing.
If zeroing fails, retry or cancel shutdown to inspect the instrument.
A forced shutdown or loss of power can leave the last demand on the
instrument and discard pending shot records. Check the instrument and
the shot records before resuming operation.
