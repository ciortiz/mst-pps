# MST programmable power supplies V2.0

Two independent Tk applications exchange primary-current waveforms through
a common CSV file. Start each in its own terminal from the repository root.

- [Receiver](receiver/README.md) reviews, uploads and archives demand.
  Run `.venv/bin/python -m receiver.main`.
- [Generator](generator/README.md) prepares and publishes candidates.
  Run `.venv/bin/python -m generator.main`.

Start the receiver before publishing. Commit in the generator writes the
CSV. Commit in the receiver uploads both channels to the instrument.
Choose Help -> Guide in either application to open its operator guide.

## Setup

Use Linux with Tk and a virtual environment containing the dependencies
in `requirements.txt`. Both programs read the ignored `config.ini` or fall
back to [config.example.ini](config.example.ini) in offline test mode.
Run `cp -n config.example.ini config.ini` to create a local copy.

Live operation requires the PLC multicast endpoint, instrument address
and TCP port, `test_mode = no`, and a restart of both applications. Live
shot recording requires the facility's MDSplus Python bindings and access
to the MST tree. Live receiver startup programs zero demand.

## Repository layout

- `generator/` and `receiver/` each contain a launcher and separate model,
  view and controller packages.
- `constants.py` holds limits and conversions. `shared/` contains settings,
  the PLC listener, widgets, dialogs and utilities.
- `files/` holds live data. Provide `common.csv` and `receiver_files/` there.
  Test mode creates separate storage under `test-files/`. The CSV contains
  BT time and current, then BP time and current, in ms and kA. NaNs pad
  the shorter waveform.
- `archive/oscillations/` and `examples/` contain inactive prototypes.
- `tests/` contains offline checks. Run
  `.venv/bin/python -m unittest discover -s tests` in test mode with a display
  to include the GUI tests.
