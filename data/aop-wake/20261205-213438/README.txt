Phrases: Piper TTS (piper-tts, voices en_US-lessac-medium, en_GB-alan-medium from rhasspy/piper-voices), Python API (the piper CLI cut clips short).
Noise: data/lpai-capture/20261205-205939/lpai-S16_LE-3ch.wav ch0.
Model: openWakeWord 0.4.0 hey_jarvis_v0.1.onnx, onnxruntime 1.32.0, Python 3.12 (uv venv).
Script: harness/aop-wake/sweep.py
Live daemon: 96000 B/s from hw:0,1; CPU 4.7% and 6.0% of one core (30 s and 60 s windows, one onnxruntime thread, 2 threads total).
