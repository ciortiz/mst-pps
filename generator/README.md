# Signal generator operator guide

## How do I prepare a waveform?

1. Check the title and MST status. [TEST] means the session uses simulated
status and local test files. In live operation, check that the receiver is
running before publishing waveforms.

2. Choose RFP or Tokamak. Enter the desired plasma current in kA, toroidal
field in G and timing in ms. Choose Preview to plot both waveforms.
The solid curves show your last commit in this session. Dashed curves
show candidates wherever they differ.

3. Check both the BT and BP plots. View -> Zoom changes the time window.
Enter two times in either order. Each rounds to 0.1 ms on leaving the
entry. Choose distinct times and press Done. Reset and then Done show the
full interval again. View also lets you hide plots or the notebook.
Help -> Hardware info shows the transformer and current limits.

4. Choose Commit below the separator to publish both waveforms to the
common file. Wait for "Waveforms committed". The receiver operator must
review and upload the new candidates separately.

## How do I adjust BP for magnetising current?

Enable Counteract magnetising current above the editor. Preview fills in
the plasma flat-top. For loaded or manually changed BP demand, supply the
start and end in ms. Verify both times before committing. You can also
enable adjustment after committing while the same shot is still displayed.

Confirm that the receiver actually uploaded your program. The generator
only knows when it published the file. After the next shot, it reads
`\mraw_ops::mag_cur_rogow_r` from the local MST tree, allowing up to 65 s
for data to appear. It converts seconds to ms and multiplies the signal by
-6.0 to obtain primary kA. It adds this current to nonzero BP samples from
flat-top start through end, clipping to the BP limits. BT is unchanged.

Review the reference shot, clipping indication and plot before committing.
No correction is published automatically. Turning adjustment off stops
future reads. Use Clear changes to discard a preview. A new commit starts
a new wait. If you change the candidate before the signal arrives, the
generator skips the adjustment to preserve your edits. Offline test mode
does not read the tree.

## Which times does the template set for me?

Both templates apply BP bias from -13.9 to 0.5 ms. The BP flat-top starts
at 0.6 ms. The ramp-down interval specifies when the ramp starts and when
plasma-current demand reaches zero. Set BP bias below plasma current.

RFP holds the initial BT flat-top from -1.3 to 3 ms. Use the legacy reversal
time for the empirical estimate (at least 3.1 ms) or enter your own time.
The reversal flat-top starts at 12 ms by default. Enable Ramp F under
Advanced to specify when the ramp starts. The valid F interval depends
on the requested plasma current. Check the range below the entries if F
turns red.

Tokamak starts the BT ramp at -7 ms and reaches flat-top at -1 ms. BT
holds until BP reaches zero. Core-cocking starts 5 ms later at 24 kA
opposite the initial polarity, ends at 100 ms and returns to zero at
104 ms. End BP ramp-down before 95 ms. Edit the BT points manually to
change these settings.

## How do I add oscillations?

Both templates default to 100 Hz. RFP defaults to 0.9 x F for BT and
20 kA of plasma current for BP, with constant amplitudes.

Under Advanced, check Superimpose oscillations and open (settings). Set
each channel independently. Choose Done to keep the settings on this
tab, then Preview to see the result. Uncheck the box and preview again
to see the background alone.

BP amplitude is in plasma kA and follows the plasma current polarity.
RFP BT amplitude multiplies the signed primary current equivalent to F.
With the default signs, equal phases give opposing changes. Tokamak BT
amplitude is a percentage of the signed BT flat-top current. Enter 10
for 10 percent. Set both amplitudes to zero on a channel to leave its
background unchanged.

Enter equal start and end values for constant amplitude or frequency.
Different values give a linear ramp. Frequency rounds to 0.01 Hz. Enter
phase in multiples of pi from -2 to 2, with up to five decimal places.
A sine phase of 0.5 starts at the
positive peak before polarity scaling. A triangle starts at zero and
rises after the specified delay in ms. Both channels return to their
backgrounds when BP starts ramping down, including on the Tokamak tab.

The grid spacing is 0.1 ms. Use frequencies from 0 to 5000 Hz. At 5000 Hz
there are only two samples per cycle, so a zero-phase sine samples to
zero. Phase 0.5 gives alternating positive and negative peaks at that
frequency. Just below 5000 Hz the sample locations drift across the
peaks, making a constant amplitude look modulated. Lower the frequency
to see more points per cycle. Triangle corners also lose detail as
frequency rises. Inspect both sampled traces before Commit.

## How do I change just part of a waveform?

Use Operate -> Arithmetic. Choose a channel and an inclusive interval
in ms. Either time order works. Equal times edit one sample. Add and
Subtract use primary kA. Multiply and Divide use a scale factor. Operands
round to five decimal places. Done updates the candidate. The other
channel stays unchanged. Check both edges of the interval for steps.

## How do I edit individual points?

Enter one pair per line below the notebook, with time in ms followed by a
comma and primary current in kA. For example, 12.5, 1.25 specifies 1.25 kA
at 12.5 ms. Use increasing times from -14 to 106 ms. Times are rounded
to 0.1 ms and currents to five decimal places.

Leave the text box to validate both fields. Fix any red entries before
proceeding. The last valid plot stays visible while an error remains.
Clicking Commit with pending edits first leaves the editor. Review the
updated plot before choosing Commit again.

## How do I undo changes or recall settings?

Below the text boxes, Clear changes restores the latest commit. Previous
loads the one before it for review. This history starts at zero when the
program opens.
Operate -> Zero waveforms loads a zero candidate for both channels.

On each tab, Clear changes recalls the latest successful preview or the
initial settings if none exist. Previous recalls the preview before that.
These two sets of controls and oscillation settings survive a restart.
Choose Preview to apply recalled settings to the plot.

## How do I save or load a local copy?

Leave the editor and resolve any validation warnings. File -> Save stores
the candidate CSV under the local saved-waveform directory. File -> Load ->
Local opens a CSV for review.

File -> Load -> MDSplus retrieves interpolated primary demands by
ten-digit MST shot number. Choose Both, BT or BP. Loading one channel
keeps the other plotted waveform unchanged. Today's shots use the local tree.
Earlier dates use the archive server in config.ini. Each selected channel needs
the full 10 kHz record in seconds and amperes. The editor displays ms
and kA, ending at the last recorded sample (105.9 ms). Review the plot
before committing. Loading or saving does not publish a waveform.

## Why is Commit unavailable?

Check for unfinished edits, validation notices or missing PLC data. Commit
is also disabled after publication until you prepare another candidate.
If the receiver started or was reset after publication, wait for
"Awaiting data..." on the receiver. To publish the same demand again,
preview or load the desired waveforms, review them and commit again.
