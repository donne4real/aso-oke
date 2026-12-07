---
title: Aso Oke speech
emoji: 🎙️
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

Aso Oke speech-to-text (Meta Omnilingual ASR, omniASR_LLM_1B, Apache 2.0, used as released).
Called by the main Aso Oke Space through its `/transcribe` endpoint. Hardware: small T4, sleep when idle.
Transcripts are not saved; uploaded audio is deleted after each request.
