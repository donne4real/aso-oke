---
title: Aso Oke
emoji: 🧵
colorFrom: indigo
colorTo: blue
sdk: gradio
sdk_version: 5.29.0
app_file: app.py
pinned: false
---

# Aso Oke app (main Space)

Free Yorùbá ↔ English translation and speech-to-text. Translation: NLLB-200 3.3B (CC-BY-NC 4.0, free tool only) on ZeroGPU.
Speech: Meta Omnilingual ASR in a separate small-GPU Space, called through `gradio_client`.

## Space settings needed
- Hardware: ZeroGPU (HF PRO).
- Variable `SPEECH_SPACE`: the speech Space id (for example `donne4real/aso-oke-speech`). Blank = the speech tab says "not connected".
- Variable `USAGE_REPO` (optional): a **private** dataset, e.g. `donne4real/aso-oke-usage`, for the anonymous usage counter. Blank = counter off. Variable `USAGE_SALT` (optional): any random string. `HF_TOKEN` must have **write** access to that dataset. Count with `usage-count/count_users.py`.
- Variable `SPEECH_API` (optional, default `/transcribe`).
- Variable `ABUSE_EMAIL` (optional): overrides the public "Report a problem or misuse" address (default `abuse@leyesapps.com`).
- Secret `HF_TOKEN`: needed to reach the speech Space while it is private, and to download NLLB if rate-limited.

## Still to do
- The speech Space's `app.py` must expose `api_name="transcribe"` taking one audio file and returning text. The current `speech-space-test/app.py` is the timing test and does not.
- Day 65: fully bilingual labels, diacritic buttons: **done and uploaded Nov 23** (speech tab first; speech-first positioning).
- Usage counter (aggregate counts only), privacy summary (Day 87), second-account ZeroGPU quota test.
- Not yet run: the skeleton has not been started on any hardware.
