"""Aso Oke app skeleton (Day 64, Nov 18, 2026).

Translation: NLLB-200 3.3B only (decided Nov 16), fp16, beam 5, repeat-blocker on, post-hoc glossary,
running on ZeroGPU (same settings as the Nov 13/16 speed tests that passed the 3 s gate).
Speech-to-text: NOT loaded here. The speech model needs its own Python setup, so it lives in a separate
small-GPU Space (scenario "B", Nov 13). This tab calls it through gradio_client.

Privacy: typed text is not written to disk or logged. Gradio writes audio to a temporary file, which delete_cache
removes within 15 minutes; no copy is kept. The only thing kept is an anonymous
usage row (salted hash of a random per-browser ID, the hour, and the tool used) in a PRIVATE dataset, to count
unique users for the 25-user bar. (Day 87 privacy summary must match.)
"""
import hashlib
import json
import os
import re
import time
import unicodedata
import uuid
from pathlib import Path

import gradio as gr
import spaces
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

from glossary import GLOSSARY_PAIRS

NLLB = 'facebook/nllb-200-3.3B'          # CC-BY-NC 4.0: free tool only
MAX_CHARS = 1000
GEN = dict(max_length=200, num_beams=5, no_repeat_ngram_size=3, repetition_penalty=1.2)

# Speech Space: set in Space settings -> Variables. HF_TOKEN (secret) is needed while that Space is private.
SPEECH_SPACE = os.environ.get('SPEECH_SPACE', '')        # e.g. "donne4real/aso-oke-speech"
SPEECH_API = os.environ.get('SPEECH_API', '/transcribe')
ABUSE_EMAIL = os.environ.get('ABUSE_EMAIL', 'abuse@leyesapps.com')   # public report address; set empty to hide

# ---------------- anonymous usage counter (for the 25-user bar) ----------------
# Keeps ONLY: a salted hash of a random per-browser ID, the hour, and the tool used. Never text, audio or output.
# Needs Space settings: USAGE_REPO (a PRIVATE dataset, e.g. "donne4real/aso-oke-usage"), optional USAGE_SALT, and an
# HF_TOKEN secret with write access to that dataset. Blank USAGE_REPO = counter off.
USAGE_REPO = os.environ.get('USAGE_REPO', '')
USAGE_SALT = os.environ.get('USAGE_SALT', '')
_scheduler = None
_usage_file = None
if USAGE_REPO:
    try:
        from huggingface_hub import CommitScheduler
        _usage_dir = Path('usage_logs')
        _usage_dir.mkdir(exist_ok=True)
        _usage_file = _usage_dir / f'usage-{uuid.uuid4().hex}.jsonl'
        _scheduler = CommitScheduler(repo_id=USAGE_REPO, repo_type='dataset', folder_path=_usage_dir,
                                     path_in_repo='data', every=10, token=os.environ.get('HF_TOKEN'))
        print('[usage] counter ON, repo =', USAGE_REPO, flush=True)
    except Exception as e:
        _scheduler = None
        print('[usage] counter OFF, could not start:', type(e).__name__, str(e)[:200], flush=True)
else:
    print('[usage] counter OFF: USAGE_REPO is not set', flush=True)


def log_usage(uid, kind):
    """Call AFTER a request succeeds. Never raises: a logging problem must not break a translation."""
    if not (_scheduler and _usage_file and uid):
        print('[usage] skipped: scheduler =', bool(_scheduler), ', visitor id =', bool(uid), flush=True)
        return
    try:
        row = {'h': hashlib.sha256((USAGE_SALT + uid).encode('utf-8')).hexdigest()[:20],
               'hour': time.strftime('%Y-%m-%dT%H:00Z', time.gmtime()),
               'kind': kind}
        with _scheduler.lock:
            with _usage_file.open('a', encoding='utf-8') as f:
                f.write(json.dumps(row) + '\n')
        print('[usage] row written:', kind, flush=True)
    except Exception as e:
        print('[usage] write failed:', type(e).__name__, flush=True)


def _init_uid(value):
    return value or uuid.uuid4().hex

# ---------------- text helpers ----------------
_TONES = {'̀', '́', '̂', '̃', '̄', '̆', '̌', '̇'}


def normalize_yoruba(text):
    nfd = unicodedata.normalize('NFD', text)
    return unicodedata.normalize('NFC', ''.join(c for c in nfd if c not in _TONES))


def _norm(text):
    return normalize_yoruba(text).lower().replace('-', ' ')


# longest terms first so "Obafemi Awolowo" wins over "Awolowo"
_PAIRS = sorted(((_norm(yo), en, yo) for yo, en in GLOSSARY_PAIRS), key=lambda p: len(p[0]), reverse=True)


def _tone_blind_pattern(target):
    """Regex matching `target` whatever tone marks the text carries (under-dots must still match)."""
    tone_class = '[' + ''.join(sorted(_TONES)) + ']*'
    letters = (c for c in unicodedata.normalize('NFD', target) if c not in _TONES)
    return re.compile(r'\b' + ''.join(re.escape(c) + tone_class for c in letters) + r'\b', re.IGNORECASE)


def _ensure_form(output, target, variants):
    """Make `target` appear in `output` exactly as written, tone marks included."""
    output = unicodedata.normalize('NFC', output)
    if unicodedata.normalize('NFC', target).lower() in output.lower():
        return output
    # the name is there but with other tone marks: put the canonical spelling in
    nfd_output = unicodedata.normalize('NFD', output)
    pat = _tone_blind_pattern(target)
    if pat.search(nfd_output):
        return unicodedata.normalize('NFC', pat.sub(lambda _: target, nfd_output, count=1))
    for v in variants:
        pat = re.compile(r'\b' + re.escape(v) + r'\b', re.IGNORECASE)
        if pat.search(output):
            return pat.sub(target, output, count=1)
    return output


def apply_glossary(source, translation, to_yo):
    """Post-hoc replacement (NOT force_words_ids). Only fixes a name the model already produced in another form."""
    if not to_yo:                      # Yoruba source: find the Yoruba term, enforce the English one
        src = _norm(source)
        for yo_norm, en, yo in _PAIRS:
            if re.search(r'\b' + re.escape(yo_norm) + r'\b', src):
                translation = _ensure_form(translation, en, [yo, yo_norm])
    else:                              # English source: find the English term, enforce the Yoruba one
        src = source.lower()
        for yo_norm, en, yo in _PAIRS:
            if re.search(r'\b' + re.escape(en.lower()) + r'\b', src):
                translation = _ensure_form(translation, yo, [en])
    return translation


# ---------------- model, loaded once when the Space starts ----------------
tok = {'en': AutoTokenizer.from_pretrained(NLLB, src_lang='eng_Latn'),
       'yo': AutoTokenizer.from_pretrained(NLLB, src_lang='yor_Latn')}
model = AutoModelForSeq2SeqLM.from_pretrained(NLLB, torch_dtype=torch.float16).eval()
model.to('cuda')                       # ZeroGPU attaches the real GPU inside @spaces.GPU functions


BATCH = 8          # sentences translated together; keeps GPU memory bounded
PIECE_CHARS = 300  # a sentence longer than this is cut at a comma or space (the model reads about 200 tokens)

# A full stop that ends a sentence, except after common abbreviations and single capital initials.
_SENTENCE_END = re.compile(
    r'(?<=[.!?…])(?<!\bMr\.)(?<!\bMrs\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bProf\.)(?<!\bSt\.)(?<!\bvs\.)'
    r'(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\betc\.)(?<!\b[A-Z]\.)\s+')


def _cut_long(piece):
    out = []
    while len(piece) > PIECE_CHARS:
        window = piece[:PIECE_CHARS]
        cut = max(window.rfind(', '), window.rfind('; '), window.rfind(': '))
        cut = cut + 1 if cut > PIECE_CHARS // 3 else window.rfind(' ')
        if cut <= 0:
            cut = PIECE_CHARS                      # no space at all: hard cut
        out.append(piece[:cut].strip())
        piece = piece[cut:].strip()
    if piece:
        out.append(piece)
    return out


def split_text(text):
    """Paragraphs -> sentences -> pieces short enough for the model. Returns a list of paragraphs (lists of pieces)."""
    paragraphs = []
    for para in re.split(r'\n\s*\n', text.strip()):
        pieces = []
        for line in para.split('\n'):
            for sentence in _SENTENCE_END.split(line.strip()):
                pieces.extend(_cut_long(sentence.strip()))
        if pieces:
            paragraphs.append(pieces)
    return paragraphs


@spaces.GPU(duration=30)      # shorter reservation: ZeroGPU checks the requested time against the visitor's free quota
def _generate(texts, to_yo):
    """Translate a list of short texts; returns a list of the same length."""
    t = tok['en'] if to_yo else tok['yo']
    target = t.convert_tokens_to_ids('yor_Latn' if to_yo else 'eng_Latn')
    out = []
    for i in range(0, len(texts), BATCH):
        inp = t(texts[i:i + BATCH], return_tensors='pt', padding=True, truncation=True, max_length=200).to('cuda')
        with torch.no_grad():
            ids = model.generate(**inp, forced_bos_token_id=target, **GEN)
        out.extend(t.batch_decode(ids, skip_special_tokens=True))
    return out


QUOTA_MSG = ('Ìwọ̀n ọ̀fẹ́ tí a lè lò lónìí ti tán. Jọ̀wọ́ padà wá lẹ́yìn wákàtí díẹ̀. / '
             'The free daily limit for this tool has been reached. Please come back in a few hours.')


def _is_quota_error(exc):
    """True for a ZeroGPU quota / GPU-limit error (these arrive as gr.Error or as a ZeroGPU exception)."""
    text = ' '.join([type(exc).__name__, str(getattr(exc, 'title', '') or ''), str(exc)]).lower()
    return 'quota' in text or 'gpu limit' in text or 'runs limit' in text or 'pending credits' in text


def _translate(text, to_yo, uid=None):
    text = (text or '').strip()
    if not text:
        return 'Kọ́kọ́ kọ nǹkan kan sí i. / Type something first.'
    if len(text) > MAX_CHARS:
        return f'Ọ̀rọ̀ náà gùn jù (o pọ̀ jù {MAX_CHARS}). / Text too long (max {MAX_CHARS} characters).'
    paragraphs = split_text(text)
    flat = [piece for para in paragraphs for piece in para]
    try:
        translated = _generate(flat, to_yo)
    except Exception as exc:
        # No traceback or user text is shown or logged.
        if _is_quota_error(exc):
            return QUOTA_MSG
        if isinstance(exc, gr.Error):
            raise
        return 'Ìtumọ̀ kò ṣiṣẹ́ báyìí, jọ̀wọ́ gbìyànjú lẹ́ẹ̀kan sí i. / Translation failed, please try again.'
    done = iter(apply_glossary(src, out, to_yo) for src, out in zip(flat, translated))
    result = '\n\n'.join(' '.join(next(done) for _ in para) for para in paragraphs)
    log_usage(uid, 'en_yo' if to_yo else 'yo_en')
    return result


def translate_yo_en(text, uid=None):
    return _translate(text, to_yo=False, uid=uid)


def translate_en_yo(text, uid=None):
    return _translate(text, to_yo=True, uid=uid)


# ---------------- speech tab: calls the separate speech Space ----------------
SPEECH_WAKING = ('Ẹ̀rọ ìgbọ́hùn ń jí. Jọ̀wọ́ gbìyànjú lẹ́ẹ̀kan sí i ní bí ìṣẹ́jú mẹ́ta. / '
                 'The speech service is waking up. Please try again in about 3 minutes.')
SPEECH_OFF = ('Ẹ̀rọ ìgbọ́hùn ti wà ní pípa báyìí. Jọ̀wọ́ padà wá nígbà mìíràn. / '
              'The speech service is switched off right now. Please come back later.')
SPEECH_FAILED = ('Ìkọ̀wé ohun tí a sọ kò ṣiṣẹ́, jọ̀wọ́ gbìyànjú lẹ́ẹ̀kan sí i. / Transcription failed, please try again.')
SPEECH_UNAVAILABLE = ('Ẹ̀rọ ìgbọ́hùn kò sí lárọ̀ọ́wọ́tó báyìí. Jọ̀wọ́ gbìyànjú nígbà mìíràn. / '
                      'The speech service is not available right now. Please try again later.')


# How the speech Space's replies start when it did NOT transcribe (see speech-space/app.py). These are not counted.
SPEECH_FAILURE_REPLIES = ('Speech model failed to load.', 'No audio received.', 'Audio too long', 'Transcription failed')


def _speech_error_message():
    """Pick the message from the speech Space's real state, so a visitor is not told to wait when waiting cannot help."""
    try:
        from huggingface_hub import HfApi
        stage = str(HfApi().get_space_runtime(SPEECH_SPACE, token=os.environ.get('HF_TOKEN')).stage)
    except Exception:
        return SPEECH_UNAVAILABLE
    if stage == 'PAUSED':                                    # only a manual restart brings it back
        return SPEECH_OFF
    if stage in ('STOPPED', 'SLEEPING', 'BUILDING', 'APP_STARTING', 'RUNNING_APP_STARTING'):  # STOPPED = asleep
        return SPEECH_WAKING
    if stage in ('RUNNING', 'RUNNING_BUILDING'):
        return SPEECH_FAILED
    return SPEECH_UNAVAILABLE


SPEECH_TIMEOUT = float(os.environ.get('SPEECH_TIMEOUT', '120'))   # seconds a visitor waits (and holds a slot) at most
_speech_client = None                                              # reused between requests; dropped after any failure


def _call_speech(path):
    """Call the speech Space with a time limit. A reused client can be stale after the Space slept or restarted,
    so a failed reused client is replaced and tried once more. A timeout is not retried."""
    global _speech_client
    from gradio_client import Client, handle_file
    reused = _speech_client is not None
    for _ in range(2):
        try:
            if _speech_client is None:
                _speech_client = Client(SPEECH_SPACE, hf_token=os.environ.get('HF_TOKEN'))   # wakes a sleeping Space
            job = _speech_client.submit(handle_file(path), api_name=SPEECH_API)
            try:
                return job.result(timeout=SPEECH_TIMEOUT)
            except TimeoutError:
                job.cancel()
                _speech_client = None
                raise
        except TimeoutError:
            raise
        except Exception:
            _speech_client = None
            if not reused:
                raise
            reused = False
    raise RuntimeError('speech call failed')        # not reached; keeps the function's exit explicit


def transcribe_audio(path, uid=None):
    if not path:
        return 'Gba ohùn sílẹ̀ tàbí kọ́kọ́ gbé fáìlì sókè ná. / Record or upload audio first.'
    if not SPEECH_SPACE:
        return 'Ìgbọ́hùn-sí-ọ̀rọ̀ kò tíì wà. / Speech-to-text is not connected yet (SPEECH_SPACE is not set).'
    try:
        out = _call_speech(path)
        if not str(out).startswith(SPEECH_FAILURE_REPLIES):
            log_usage(uid, 'speech')
        return out
    except Exception as e:
        print('[speech] call failed:', type(e).__name__, flush=True)
        return _speech_error_message()


# ---------------- UI (bilingual labels come on Day 65) ----------------
DISCLAIMER = (
    '⚠️ **Ìkìlọ̀ / Disclaimer:** Translation is computer-generated and can be wrong. '
    'For important documents, use a professional human translator. '
    '**Yorùbá → English is the weaker direction, and Google Translate is currently stronger for it** '
    '(on our 100-sentence test, Nov 2026). English → Yorùbá is closer but still imperfect. '
    'Standard Yorùbá only; regional dialects may do worse. Free, non-commercial use only.'
)

# Buttons that add a Yorùbá letter to the end of the Yorùbá box, for keyboards that cannot type them.
# Written as escapes so every letter stays in one Unicode form (NFC).
DIACRITICS = ['ẹ', 'ọ', 'ṣ', 'Ẹ', 'Ọ', 'Ṣ',
              'à', 'á', 'è', 'é', 'ì', 'í',
              'ò', 'ó', 'ù', 'ú', 'ń', 'ǹ']


def _add_char(ch):
    return lambda text: (text or '') + ch


def diacritic_row(target_box):
    """One small button per letter. Each appends its letter to target_box."""
    with gr.Row(variant='compact'):
        for ch in DIACRITICS:
            gr.Button(ch, size='sm', min_width=40).click(_add_char(ch), target_box, target_box, api_name=False)


# delete_cache: every 5 minutes, delete uploads older than 10 minutes
with gr.Blocks(title='Aso Oke', delete_cache=(300, 600)) as demo:
    uid_state = gr.BrowserState(None, storage_key='aso_oke_visitor')
    gr.Markdown('# Aso Oke — Ìtumọ̀ àti Kíkọ Ohùn Yorùbá')
    gr.Markdown('**Free Yorùbá ↔ English translation and speech-to-text / Ìtumọ̀ Yorùbá ↔ Gẹ̀ẹ́sì àti yíyí ọ̀rọ̀ sísọ padà sí kíkọ̀ ní ọ̀fẹ́**')
    gr.Markdown(DISCLAIMER)
    gr.Markdown('**Privacy / Àṣírí:** Your text is not saved. Your audio is held in a temporary file so it can be '
                'transcribed, then deleted automatically, usually within 15 minutes. We only count visits anonymously '
                '(a random ID, the hour and which tool was used) so we know if anyone is using this. / '
                'A kì í tọ́jú ọ̀rọ̀ rẹ. Fáìlì ohùn rẹ wà fún ìgbà díẹ̀ kí a lè kọ ọ́ sílẹ̀, lẹ́yìn náà yóò parẹ́ fúnra rẹ̀, '
                'nígbà púpọ̀ láàárín ìṣẹ́jú mẹ́ẹ̀ẹ́dógún. '
                'A ma ń kà ìbẹ̀wò ni orúkọ àṣírí nìkan, pẹ̀lú nọ́mbà ìdánimọ̀ àìròtẹ́lẹ̀, àkókò àti irinṣẹ́ tí a lò, kí a lè mọ̀ bóyá ẹnikẹ́ni ń lò ó.')
    if ABUSE_EMAIL:
        gr.Markdown(f'**Report a problem or misuse / Fi ìṣòro tàbí ìlòkulò tó wa létí:** {ABUSE_EMAIL}')
    gr.Markdown('**Main tool / Ohun èlò pàtàkì: Ohùn sí Ọ̀rọ̀ (Speech-to-Text).** Translation is a free helper tab. '
                'On 10 test clips this speech model made fewer errors than Google Translate’s Yorùbá voice input (a small test, Nov 2026). '
                'On a small screen, tap the tab names below (or the “…” menu) to switch.')

    with gr.Tab('Ohùn sí Ọ̀rọ̀ / Speech-to-Text'):
        gr.Markdown('Yorùbá audio, 30 seconds or less. / Ohùn Yorùbá, ìṣẹ́jú-àáyá ọgbọ̀n tàbí kí ó kéré sí i. '
                    'The first request after a quiet spell can take a few minutes. / '
                    'Ìbéèrè àkọ́kọ́ lẹ́yìn ìgbà tí a kò lò ó lè gba ìṣẹ́jú díẹ̀.')
        audio = gr.Audio(sources=['microphone', 'upload'], type='filepath', label='Ohùn Yorùbá / Yorùbá audio')
        stt_btn = gr.Button('Kọ ọ́ sílẹ̀ / Transcribe', variant='primary')
        stt_out = gr.Textbox(label='Ọ̀rọ̀ tí a kọ / Transcription', lines=5, interactive=False, show_copy_button=True)
        stt_btn.click(transcribe_audio, [audio, uid_state], stt_out, api_name='transcribe_proxy')

    with gr.Tab('Ìtumọ̀ / Translation'):
        gr.Markdown('Free translation has a daily limit: a visitor who is not signed in gets only a few translations a day. '
                    'Signing in to a free huggingface.co account gives more. Speech-to-text is not affected. / '
                    'Ìtumọ̀ ọ̀fẹ́ ní ààlà lójoojúmọ́. Wọlé sí huggingface.co (ọ̀fẹ́) láti rí púpọ̀ sí i.')
        gr.Markdown('### Yorùbá → English  (Yorùbá sí Gẹ̀ẹ́sì)')
        yo_in = gr.Textbox(label='Yorùbá', lines=4, max_lines=10, placeholder='Kọ ọ̀rọ̀ Yorùbá síbí... / Type Yorùbá here...')
        diacritic_row(yo_in)
        yo_btn = gr.Button('Túmọ̀ sí Gẹ̀ẹ́sì / Yorùbá → English', variant='primary')
        en_out = gr.Textbox(label='English / Gẹ̀ẹ́sì', lines=4, interactive=False, show_copy_button=True)

        gr.Markdown('### English → Yorùbá  (Gẹ̀ẹ́sì sí Yorùbá)')
        en_in = gr.Textbox(label='English / Gẹ̀ẹ́sì', lines=4, max_lines=10, placeholder='Type English here... / Kọ Gẹ̀ẹ́sì síbí...')
        en_btn = gr.Button('Túmọ̀ sí Yorùbá / English → Yorùbá', variant='primary')
        yo_out = gr.Textbox(label='Yorùbá', lines=4, interactive=False, show_copy_button=True)
        yo_btn.click(translate_yo_en, [yo_in, uid_state], en_out, api_name='yo_to_en')
        en_btn.click(translate_en_yo, [en_in, uid_state], yo_out, api_name='en_to_yo')

    demo.load(_init_uid, uid_state, uid_state, api_name=False)


if __name__ == '__main__':
    demo.queue().launch()
