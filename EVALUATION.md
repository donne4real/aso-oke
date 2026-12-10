# Aso Oke: evaluation

Every number this project states publicly, with what it was measured on and how. If a number appears anywhere else (README, whitepaper, posts, the app), it should match this page. Last updated **Dec 7, 2026**.

**How to read the scores**
- **WER (word error rate):** wrong, missing and extra words ÷ words in the correct transcript. Lower is better. 32% means about 1 word in 3 is wrong.
- **Tone marks ignored:** tone marks (à á) are removed before comparing; underdots (ẹ ọ ṣ) are kept. **Tone marks counted:** they must match too. Yorùbá text online is often typed without tones, so both views matter. All text is put in the same Unicode form (NFC) first.
- **chrF:** character overlap with a correct human translation, 0–100. Higher is better.
- **n** = how many items the number rests on. Small n means a rough number.
- **Sources** are paths in the project's working folder. Not all of them are in this repository yet: notebooks and scripts that read private recordings or names stay private.

## Speech-to-text (shipped model: Meta Omnilingual ASR, `omniASR_LLM_1B`, used as released)

| Number | What it is | n | Tone marks | Date | Source |
|---|---|---|---|---|---|
| **92.6%** WER | Whisper large-v3, no fine-tune (the starting point) | FLEURS `yo_ng` test, 817 of 831 clips (clips over 30 s dropped) | ignored | baseline | `notebooks/aso-oke-baselines-cleaned.ipynb` |
| 61.4% WER | Whisper large-v3 + this project's LoRA fine-tune, 8 epochs. Failed the pre-set bar, not shipped | FLEURS test | ignored | Sep–Oct 2026 | same notebook; field report `docs/stt-epoch1-field-report.html` |
| 35.0% WER | Omnilingual, FLEURS validation split | 378 clips | ignored | Oct 1, 2026 | `notebooks/aso-oke-baselines-cleaned.ipynb` |
| **32.0%** WER | Omnilingual, FLEURS test split (the headline number) | 817 clips; all male speakers (how FLEURS Yorùbá is split) | ignored | Oct 1, 2026 | same notebook |
| 27.7% WER | Omnilingual on 2 speakers this project recorded, which no model could have seen | 6 clips, 285 words, 2 men over 50 | ignored | Oct 2026 | `notebooks/aso-oke-baselines-cleaned.ipynb` |
| 32.8% WER | Omnilingual on women's voices recorded by this project | 39 clips, 13 speakers | ignored | Oct 23, 2026 | same notebook |
| 31.5% WER | Omnilingual on all project recordings | 60 clips, 20 speakers, 2,856 words | ignored | Oct 23, 2026 | same notebook |
| 4.12 s | Time to transcribe one clip, 95th percentile (T4 GPU) | FLEURS clips, one at a time | — | Oct 2026 | `MODEL-CARD-SPEECH.md` |

**Pre-set bar (written before any result):** WER ≤ 35% and at least 5 points better than the starting point → ship in full. 32.0% passed.

### Speech vs Google Translate's Yorùbá voice input (small, rough test)

| | Tone marks counted | Tone marks ignored |
|---|---|---|
| **This project (Omnilingual)** | **52.0%** (199 / 383 words) | **25.8%** (99 / 383) |
| Google Translate voice input | 56.9% (218 / 383) | 32.9% (126 / 383) |

- **n = 10 clips**, all the same proverb, 10 different speakers (6 women, 4 men), one try each. Google heard the clips played from a laptop into a phone (one extra step its audio went through). Per clip (tone marks counted): ours better on 6, Google on 2, 2 ties.
- Read it as a direction, not proof that this model is better in general. Measured Nov 23, 2026; re-scored Dec 7 (see Corrections).
- Source: `google-speech-test/score_google_speech.py`, reference transcripts corrected by a native speaker.

## Translation (shipped model: Meta NLLB-200 3.3B, used as released)

All on the project's own **100-sentence test set** (40 Yorùbá→English, 60 English→Yorùbá), with reference translations by one paid native-speaker translator.

| Number | What it is | Date | Source |
|---|---|---|---|
| chrF **41.6** (NLLB) vs 28.0 (MADLAD-400) vs 27.8 (MADLAD + this project's LoRA adapter) | Mean of both directions; why NLLB was chosen. **Tone marks ignored, NFC** (NLLB en→yo 46.7, yo→en 36.4; with tone marks counted, NLLB en→yo is 41.4) | Nov 16, 2026 | `MODEL-CARD-TRANSLATION.md` |
| **75 of 100** judged fine (NLLB) vs 27 (MADLAD) | Blind read, outputs shuffled and unlabelled | Nov 16, 2026 | same |
| Google **89** vs NLLB **68** of 100 judged fine | Second blind read. Yorùbá→English: Google 35/40, NLLB 18/40. English→Yorùbá: Google 54/60, NLLB 50/60 | Nov 19, 2026 | `day57-test-set/` blind-read files |
| chrF Yorùbá→English: Google 44.5, NLLB 36.4 | tone marks counted | Nov 19, 2026 | `MODEL-CARD-TRANSLATION.md` |
| chrF English→Yorùbá: Google 43.3, NLLB 41.4 (tone marks ignored: 48.4 vs 46.7) | | Nov 19, 2026 | same |
| 0.84 s / 1.35 s | Time per sentence, 95th percentile, Yorùbá→English / English→Yorùbá, on the live hosting (ZeroGPU) | Nov 2026 | same |
| 5.6 s, then 3 s | A 964-character, two-paragraph text, first run then later runs | Dec 5, 2026 | `WEEKLY-SPRINT.md` (one run) |

**Limits:** one reference translator; both blind reads were done by one reader (the project owner, a native speaker but not a linguist); 100 sentences. **Google Translate is better at translation**, most of all Yorùbá→English, and the app says so.

## Running the service

| Number | What it is | n | Date |
|---|---|---|---|
| about 2 minutes | Speech service waking from sleep (the app's message says about 3) | 3 runs, one evening, rough timing | Dec 5, 2026 |
| 2–3 translations a day | What a visitor who is not signed in gets before the free GPU limit (Hugging Face's ZeroGPU quota) | 2 runs | Dec 2, 2026 |

## Native-speaker check of the launch version (Dec 2026)

**9 Yorùbá speakers** (volunteers, finished forms only) rated **15 translations** from the live app, from 1 (wrong meaning) to 5 (natural and correct).

| Direction | Ratings | Mean (1–5) | Rated 4–5 (good or better) | Rated 1–2 |
|---|---|---|---|---|
| English → Yorùbá | 10 sentences × 9 | 4.29 | 80% | 1% |
| Yorùbá → English | 5 sentences × 9 | 4.22 | 78% | 2% |

**Weakest sentences:** #8 "I forgot my phone at home, so I could not call you." (3 of 9 rated it 4–5), #13 "Ṣé o lọ sọjà ni àna?" (3 of 9), then #5 and #7 (5 of 9 each). These are rated lowest, and the reasons people gave go to the next review.

**Rules set before reading any answers:** at least 8 finished forms before publishing; both tone views reported if the typing task were scored.

**Limits:** 15 sentences only. The raters are people the project owner knows, some of them relatives; most received a small thank-you payment after finishing. Both may make ratings kinder. The raters did not see Google's translations, so this says nothing about Aso Oke against Google (on that, see the blind read above: **Google is better at translation**). A direction, not a verdict.

**Typing task: no score reported.** The form also asked people to type what they hear in 10 recordings. All 10 are the same proverb read by different speakers, so most people typed it once and used the same text for every recording, and most typed without the dots under ẹ/ọ/ṣ. That measures knowing the proverb, not listening, so we do not report a human listening score or a people-vs-model comparison. This is a change from the plan, which was to score it; the change was made after seeing the answers, and it is stated here for that reason. The answers did confirm the proverb's wording. A better listening test (different sentences per recording) is planned. The speech-vs-Google numbers above do not use this task and are unchanged.

## Corrections

- **Dec 7, 2026:** the speech-vs-Google numbers with tone marks counted were first published as **43.2% (ours) vs 49.2% (Google)**. A scoring bug treated tone marks on ẹ/ọ/ṣ as punctuation, so those words were split and their tones were never compared. Fixed and re-scored: **52.0% vs 56.9%**. The tone-ignored numbers and the direction of the result did not change. The headline 32.0% was not affected (it ignores tone marks and used different code).
