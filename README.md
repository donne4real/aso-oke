# Aso Oke: Yorùbá speech-to-text and translation

A free web tool that writes down spoken Yorùbá and translates between Yorùbá and English. Built solo, in public, on a $400 budget, launching **December 13, 2026**.

**Try it:** [huggingface.co/spaces/donne4real/aso-oke](https://huggingface.co/spaces/donne4real/aso-oke)

> *Aṣọ òkè* is the handwoven cloth of the Yorùbá people: a project built thread by thread.

## Why

Speech AI is strong in English and weak in languages with little online data. On the standard FLEURS Yorùbá test set (817 clips scored), OpenAI's Whisper large-v3 got **92.6%** of words wrong in my own baseline run. That's effectively unusable.

## What it does

- **Speech-to-text (main feature):** record or upload up to 30 seconds of Yorùbá and get the text back with tone marks.
- **Translation (free helper):** Yorùbá → English and English → Yorùbá, up to 1,000 characters, with a glossary that keeps 52 Yorùbá place and person names spelled correctly.
- Bilingual interface, plus on-screen buttons for Yorùbá letters with tone marks.

## Results so far

| What | Result | Notes |
|---|---|---|
| Whisper large-v3 (baseline) | 92.6% word error rate | FLEURS `yo_ng` test, 817 clips |
| **Omnilingual ASR (shipped)** | **32.0%** word error rate | Same test set, no extra training |
| ... on speakers it had never heard | 27.7% | Project's own recordings |
| ... on women's voices | 32.8% | |
| Speech vs Google Translate's Yorùbá voice input | 52.0% vs 56.9% word error (tone marks counted); 25.8% vs 32.9% (ignored) | **Small, rough test:** 10 clips, one proverb, one try each. Not proof of being better in general. |
| Translation vs Google Translate | Google is better: 89 vs 68 of 100 sentences judged fine | One blind reader, 100 sentences. The app says so. |

I publish every result, including the ones where Google is ahead. Every number, with its sample size, method and source: [`EVALUATION.md`](EVALUATION.md). A native-speaker check of the launch version is in progress.

## How it's built

| Part | Choice | Why |
|---|---|---|
| Speech model | Meta **Omnilingual ASR** (`omniASR_LLM_1B`), used as released | Passed the 35% word-error bar set before testing. A Whisper fine-tune I trained did not. |
| Translation model | Meta **NLLB-200 3.3B**, used as released | Beat MADLAD-400 (and my own LoRA adapter for it) on the project's test set and a blind human read |
| Glossary | Post-processing that puts canonical tone-marked names back in | Simple, testable, auditable |
| Hosting | Two Hugging Face Spaces: the main app on ZeroGPU, speech on a small T4 that sleeps when idle | Keeps cost inside the budget. After sleeping, the first speech request takes about 2 minutes. |

## Repository layout

```
aso-oke-app/        main Gradio app (translation, glossary, calls the speech Space)
speech-space/       speech-to-text Space (Docker, T4 GPU)
app-tests/          46 tests for both apps (models are mocked; no GPU needed)
corpus/             English–Yorùbá text corpus v1.0 (Git LFS)
docs/               the whitepaper and two field reports, in full
```

Run the tests (Python 3.11):

```
pip install -r requirements-dev.txt
python -m pytest app-tests -q
```

## Documents

The working record, published in full — including the two results that did not work.

| Document | What it is | Written |
|---|---|---|
| [Whitepaper](docs/whitepaper.html) | What the project is, how it is built, what has been learned, and the limits it admits to | Nov 23, 2026 |
| [Field report — "A Score That Broke Its Own Scale"](docs/stt-epoch1-field-report.html) | Why the Whisper fine-tune was thrown away: epoch 1 scored *worse* than not fine-tuning | Sep 22 – Oct 1, 2026 |
| [Field report — "A Result Too Flat to Trust"](docs/lora-pilot-field-report.html) | Why the translation LoRA adapter was thrown away: it added almost nothing measurable | Sep 16–17, 2026 |

The whitepaper is the Nov 23 snapshot, not today's state: the shipped speech model is Omnilingual ASR (32.0% WER), not the fine-tune, and the shipped translator is NLLB-200 3.3B, not the LoRA adapter. The two field reports are the evidence for both decisions. [`docs/README.md`](docs/README.md) sets out what changed after each document was written.

Personal identifiers — the two people who did the reviewing and translating, and the recruited speakers' ages and home states — were removed before publication, because [`NOTICE.md`](NOTICE.md) promises that personal data is not published here. Every measured number is unchanged.

## Privacy

Typed text is not saved. Audio is kept in a temporary file only long enough to transcribe it, then deleted automatically, usually within 15 minutes. A small anonymous usage counter records a hashed browser ID, the hour and which tool was used, so I can tell whether the tool is used at all.

## Licences

- **Code** in this repository: MIT (see `LICENSE`).
- **Models and data** keep their own licences. NLLB-200 and the MAFAND-MT part of the corpus are **non-commercial only**, so the translation tool is free and non-commercial. Full attribution: [`NOTICE.md`](NOTICE.md).

## Author

Leye Ajibola · [@donne4real](https://github.com/donne4real) · building in public through December 2026
