# Documents

The project's working record, published in full — including the two results
that did not work. Each document was written at a point in time and is kept as
it was written, so the dates below matter.

| Document | What it is | Written |
|---|---|---|
| [`whitepaper.html`](whitepaper.html) | What the project is, how it is built, what has been learned so far, and the limits it admits to. Presentation edition. | Updated Nov 23, 2026 |
| [`stt-epoch1-field-report.html`](stt-epoch1-field-report.html) | "A Score That Broke Its Own Scale" — why the Whisper fine-tune was thrown away. Epoch 1 scored *worse* than not fine-tuning at all. | Sep 22 – Oct 1, 2026 |
| [`lora-pilot-field-report.html`](lora-pilot-field-report.html) | "A Result Too Flat to Trust" — why the translation LoRA adapter was thrown away. It added almost nothing measurable. | Sep 16–17, 2026 |

## What changed after each document was written

The whitepaper is the **Nov 23 snapshot**, not the current state of the
project. Reading it alone would mislead on two points, so here is the
correction in plain terms:

- **The speech model.** The whitepaper's header records the STT epoch-1 gate
  as *passed* on Sep 23. That gate was later withdrawn — the score had broken
  its own scale, which is the subject of the first field report. The model
  that actually ships is Meta's Omnilingual ASR (`omniASR_LLM_1B`), used as
  released, at **32.0%** word error on the FLEURS Yorùbá test split against
  Whisper large-v3's 92.6%. No Whisper fine-tune ships.
- **The translation model.** The whitepaper records the switch to NLLB-200
  3.3B on Nov 16, which is the model that ships. The LoRA adapter it replaced
  is retired — see the second field report for why it was never worth
  shipping.

Two further things are true now and are not in the whitepaper: the launch date
is **Dec 13, 2026** (moved from Nov 22 by a logged three-week extension, which
the whitepaper records), and a **native-speaker check of the launch version is
in progress**. The results in `../README.md` are the current ones.

## What was removed, and why

Personal identifiers were removed before publication, because
[`../NOTICE.md`](../NOTICE.md) promises that "volunteer recordings, validator
answers and other personal data are not in this repository and will not be
published".

Removed:

- the names of the **two people** who did the reviewing and translating work —
  the native-speaker reviewer who corrected the held-out transcripts and
  translated the 100-sentence test set, and the second translator who read the
  same sentences;
- the **ages and home states** of the two recruited community speakers held out
  for the unseen-speaker check, which together with a speaker code could
  identify a person. The speaker codes (`SPK02`, `SPK16`) are kept, because
  they are what makes the per-speaker numbers auditable.

Not removed: every measured number, every method, every threshold and every
dated update. The redactions are identifiers only. The list of regions the
recruited corpus covers is kept — that is aggregate data about the corpus, not
about a person.

The unredacted originals are kept in the private working copy and are not
published anywhere.

## Corrections

- Correction (Dec 7, 2026): the tone-marks-counted figures were first published as 43.2% (ours) vs 49.2% (Google). A scoring bug treated tone marks on ẹ/ọ/ṣ as punctuation, so tone-marked words were split and those tones were not compared. Fixed and re-scored: 52.0% vs 56.9%. The tone-ignored figures (25.8% vs 32.9%) did not change, and neither did the direction of the result. The numbers in `whitepaper.html` were updated in place; nothing else in it was changed.
