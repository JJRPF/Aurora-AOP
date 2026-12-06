# lpai-capture (T1)
Question: does the `lpai` Low-Power Microphone capture device on card 0 deliver audio, and in what format
(rate, channels, sample width, level)? `voice_trigger_channel: 1` in the driver's lpai config suggests one of its
channels is the voice-trigger feed.
Run (ask first; it opens the AOP audio path): `harness/lpai-capture/run.sh 5` then say a sentence at normal volume.
Reads: levels from `analyse.py` (per channel min, max, DC, RMS, dBFS, RMS per 0.5 s; sox is not installed). Pass: non-silent audio at a known format. Error bars: none
for a single capture; repeat 3 times to judge noise floor vs speech.
Ran 2026-12-05 (`data/lpai-capture/20261205-205939/`, see `docs/worklog.md`). WAVs stay local (gitignored: room audio, public repo); `result.txt`, `concurrent.txt`, `env.txt` are committed.
