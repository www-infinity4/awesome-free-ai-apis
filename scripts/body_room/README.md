# Body Room · Body of God
A silent art study based on Kris Watson's Omni symbols and Rad.io sequence. Python 3.9+, standard library only. Run these in the folder containing carts.py.

    python carts.py
    python carts.py symbols --marks '¢€¥§©®£π#*$+|π+¢'
    python carts.py room
    python carts.py rings
    python carts.py all --wav ~/storage/downloads/sample.wav
    python -m unittest discover

Keep the single quotes. Each vertical bar starts a new lane. The symbol cart lists exact characters shared across lanes once, in first appearance order. The short second lane is an example. No hidden meanings are assigned.

The room cart compares one pulse or up to two seconds of a local mono/stereo 16-bit PCM WAV. It takes 40 amplitude samples (RMS windows of about 50 ms, zero-padded at the end). Each step adds the current input to 0.22 or 0.82 times the last output. This simple memory model has no calibrated sound levels, phase, room geometry or physical material settings. The ring cart places one dot per unit on each named layer. The three studies are independent.

The default all cart saves a standalone static HTML report and data.json under ~/BodyRoom in a new folder each run. Use --out to choose another parent. Reports contain typed characters and numerical envelopes. Keep them private. No microphone, network, speaker or device control. No original audio is copied. This is a creative visualization only.

From a Termux checkout of your fork, run python ~/storage/downloads/BodyRoom.zip --repo . to copy only the source folder. Existing destinations are refused. Review git status before staging. No automatic commit or push.

## Version 2 · Repository and pattern tools

    python carts.py find vortex
    python carts.py layers
    python carts.py layers 1 3 5 7
    python carts.py repeats 'ππ|¢π+'

Find searches filenames, including hidden directories, without opening the matching scripts. In a Git checkout it uses tracked paths. Layers reports cumulative totals and exact square sides for Genesis, Rad.io and the sequence in scripts/8290 or your own positive integers. Repeats counts literal characters and reports lane numbers. All three commands print JSON.

In the full download, replace python carts.py with python ~/storage/downloads/Infinity-Carts.zip. Run with no arguments to make the silent report. The ZIP launcher copies only the Body Room sources when invoked with --repo followed by the local clone path. It refuses to replace changed files. Review changes before committing.
