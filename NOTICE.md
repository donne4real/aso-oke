# Notices and attribution

The MIT licence in `LICENSE` covers **only the code written for this project** (`aso-oke-app/`, `speech-space/`, `app-tests/`) and **the documents in `docs/`**, which are the author's own work — except where they quote third-party material, which keeps its own terms. It does not cover the models or the data below, which keep their own licences.

## Models (downloaded at run time, not stored in this repository)

| Model | Used for | Licence |
|---|---|---|
| NLLB-200 3.3B (`facebook/nllb-200-3.3B`), Meta AI | Translation | CC BY-NC 4.0: **non-commercial use only**. For this reason the translation tool is free and non-commercial. |
| Omnilingual ASR, `omniASR_LLM_1B`, Meta AI | Speech-to-text | Apache 2.0 |

## Data: `corpus/v1.0-text-final.jsonl`

This English–Yorùbá text corpus was assembled from:

- **MAFAND-MT** (English–Yorùbá news translations). Adelani et al., 2022, "A Few Thousand Translations Go a Long Way! Leveraging Pre-trained Models for African News Translation", NAACL 2022. Licence: CC BY-NC 4.0.
- **Tatoeba** sentence pairs (via OPUS), © Tatoeba contributors, tatoeba.org. Licence: CC BY 2.0 FR.

Because MAFAND-MT is non-commercial, **the corpus as a whole may be used for non-commercial purposes only**, with attribution to both sources above. Changes made: sentences selected from both sources, with religious content capped.

## Not included

Volunteer recordings, validator answers and other personal data are not in this repository and will not be published.

The documents in `docs/` were redacted before publication for the same reason: the two people who did the reviewing and translating work are named by role rather than by name, and the two recruited community speakers held out for the unseen-speaker check appear by code without their ages or home states. The speaker codes are kept because they are what makes the per-speaker word-error numbers auditable. No measured value, method, threshold or dated update was changed. `docs/README.md` lists every redaction.
