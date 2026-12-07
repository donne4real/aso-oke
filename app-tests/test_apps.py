"""Local tests for both Aso Oke apps. Real Gradio 5.29.0; the GPU libraries and models are faked.

Run (needs gradio==5.29.0, huggingface_hub<1.0, soundfile, pytest):  python -m pytest app-tests -q
These tests do NOT cover the real models, ZeroGPU, or the live Spaces.
"""
import contextlib
import datetime as dt
import importlib.util
import os
import struct
import sys
import tempfile
import types
import wave
from pathlib import Path
from unittest import mock

import pytest

ROOT = Path(__file__).resolve().parents[1]
TEMP = Path(tempfile.mkdtemp(prefix='aso-oke-gradio-'))
os.environ['GRADIO_TEMP_DIR'] = str(TEMP)
os.environ['GRADIO_ANALYTICS_ENABLED'] = 'False'

import gradio as gr                                   # noqa: E402
from gradio import route_utils                        # noqa: E402
from gradio_client import Client, handle_file         # noqa: E402


# ---------------- fakes for the GPU-only libraries ----------------
class _FakeModel:
    def eval(self):
        return self

    def to(self, *_):
        return self


class _FakePipeline:
    def __init__(self, **_):
        pass

    def transcribe(self, paths, **_):
        assert Path(paths[0]).exists()
        return ['bawo ni']


def _module(name, **attrs):
    m = types.ModuleType(name)
    m.__dict__.update(attrs)
    return m


FAKES = {
    'torch': _module('torch', float16='fp16', no_grad=contextlib.nullcontext,
                     cuda=types.SimpleNamespace(is_available=lambda: False)),
    'spaces': _module('spaces', GPU=lambda **_: (lambda f: f)),
    'transformers': _module('transformers',
                            AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda *a, **k: object()),
                            AutoModelForSeq2SeqLM=types.SimpleNamespace(from_pretrained=lambda *a, **k: _FakeModel())),
    'omnilingual_asr': _module('omnilingual_asr'),
    'omnilingual_asr.models': _module('omnilingual_asr.models'),
    'omnilingual_asr.models.inference': _module('omnilingual_asr.models.inference'),
    'omnilingual_asr.models.inference.pipeline': _module('omnilingual_asr.models.inference.pipeline',
                                                         ASRInferencePipeline=_FakePipeline),
}


def load_app(folder, env=None):
    """Import <folder>/app.py fresh, without starting its web server."""
    path = ROOT / folder / 'app.py'
    spec = importlib.util.spec_from_file_location(f'app_{folder.replace("-", "_")}', path)
    module = importlib.util.module_from_spec(spec)
    clean = {'SPEECH_SPACE': '', 'USAGE_REPO': '', 'HF_TOKEN': 'x', **(env or {})}
    with mock.patch.dict(sys.modules, FAKES), mock.patch.dict(os.environ, clean), \
            mock.patch.object(gr.Blocks, 'launch', lambda self, *a, **k: None), \
            mock.patch.object(sys, 'path', [str(path.parent), *sys.path]):
        if 'ABUSE_EMAIL' not in clean:
            os.environ.pop('ABUSE_EMAIL', None)         # patch.dict restores it afterwards
        spec.loader.exec_module(module)
    return module


def page_text(app):
    return '\n'.join(str(b.value) for b in app.demo.blocks.values() if isinstance(b, gr.Markdown))


@pytest.fixture
def wav(tmp_path):
    p = tmp_path / 'clip.wav'
    with wave.open(str(p), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(struct.pack('<h', 0) * 16000)
    return p


def uploaded_files():
    return [p for p in TEMP.rglob('*.wav') if p.is_file()]


@contextlib.contextmanager
def served(app):
    _, url, _ = app.demo.queue().launch(prevent_thread_lock=True, server_name='127.0.0.1', quiet=True)
    try:
        yield Client(url, verbose=False)
    finally:
        app.demo.close()


# ---------------- privacy ----------------
def test_speech_space_deletes_audio_right_after_transcribing(wav):
    app = load_app('speech-space')
    with served(app) as client:
        assert client.predict(handle_file(str(wav)), api_name='/transcribe') == 'bawo ni'
        assert uploaded_files() == []


@pytest.mark.parametrize('breakage', ['model_missing', 'model_raises', 'too_long'])
def test_speech_space_deletes_audio_even_when_transcription_fails(wav, breakage):
    app = load_app('speech-space')
    if breakage == 'model_missing':
        app.pipe = None
    elif breakage == 'model_raises':
        app.pipe.transcribe = mock.Mock(side_effect=RuntimeError('boom'))
    else:
        app.MAX_SECONDS = 0.1
    app.transcribe(str(wav))
    assert not wav.exists()


@pytest.mark.parametrize('folder', ['aso-oke-app', 'speech-space'])
def test_leftover_uploads_are_deleted_within_15_minutes(folder, wav):
    app = load_app(folder)
    assert app.demo.delete_cache is not None, 'delete_cache is not set'
    every, age = app.demo.delete_cache
    assert every + age <= 15 * 60
    with served(app) as client:
        # Upload only, as when someone records and never presses the button.
        import httpx
        with wav.open('rb') as f:
            httpx.post(client.src.rstrip('/') + '/gradio_api/upload', files={'files': ('clip.wav', f)}).raise_for_status()
        assert len(uploaded_files()) == 1

        class Later(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return dt.datetime.now(tz) + dt.timedelta(seconds=age + 5)

        with mock.patch.object(route_utils, 'datetime', Later):
            route_utils.delete_files_created_by_app(app.demo, age)
        assert uploaded_files() == []


def test_privacy_notice_does_not_claim_audio_is_never_saved():
    text = page_text(load_app('aso-oke-app'))
    assert 'never saved' not in text
    assert 'temporary' in text and '15 minutes' in text


# ---------------- speech error messages ----------------
def failed_message(stage):
    app = load_app('aso-oke-app', {'SPEECH_SPACE': 'someone/speech'})
    runtime = mock.Mock(side_effect=OSError('no access')) if stage is None \
        else mock.Mock(return_value=types.SimpleNamespace(stage=stage))
    with mock.patch('gradio_client.Client', side_effect=RuntimeError('down')), \
            mock.patch('huggingface_hub.HfApi.get_space_runtime', runtime):
        return app.transcribe_audio('clip.wav')


def test_paused_service_is_not_reported_as_waking_up():
    msg = failed_message('PAUSED')
    assert 'switched off' in msg
    assert 'waking' not in msg and 'minute' not in msg


# STOPPED is what a paid-hardware Space reports when it has gone to sleep; it wakes on a visit (HF docs, Gradio client).
@pytest.mark.parametrize('stage', ['STOPPED', 'SLEEPING', 'BUILDING', 'APP_STARTING', 'RUNNING_APP_STARTING'])
def test_starting_service_says_to_wait_about_three_minutes(stage):
    msg = failed_message(stage)
    assert 'waking up' in msg and 'about 3 minutes' in msg


def test_failure_while_running_is_reported_as_a_failure_not_a_wake_up():
    msg = failed_message('RUNNING')
    assert 'Transcription failed' in msg
    assert 'waking' not in msg


@pytest.mark.parametrize('stage', [None, 'RUNTIME_ERROR'])
def test_unknown_or_broken_service_does_not_promise_it_will_wake(stage):
    msg = failed_message(stage)
    assert 'not available' in msg
    assert 'waking' not in msg


# ---------------- abuse report address ----------------
def test_report_address_is_shown_when_set():
    text = page_text(load_app('aso-oke-app', {'ABUSE_EMAIL': 'report@example.org'}))
    assert 'report@example.org' in text


def test_project_report_address_is_shown_without_any_setting():
    assert 'abuse@leyesapps.com' in page_text(load_app('aso-oke-app'))


# ---------------- usage counter: only successful transcriptions count toward the 25-user bar ----------------
def transcribe_through_main_app(speech_output):
    app = load_app('aso-oke-app', {'SPEECH_SPACE': 'someone/speech'})
    client = mock.Mock()
    client.return_value.submit.return_value.result.return_value = speech_output
    with mock.patch('gradio_client.Client', client), mock.patch('gradio_client.handle_file', lambda p: p), \
            mock.patch.object(app, 'log_usage') as log:
        shown = app.transcribe_audio('clip.wav', 'visitor-1')
    return shown, log


@pytest.mark.parametrize('breakage', ['model_missing', 'no_audio', 'model_raises', 'too_long'])
def test_failure_reply_from_speech_space_is_shown_but_not_counted(wav, breakage):
    speech = load_app('speech-space')          # the real speech app produces the reply, so the two cannot drift apart
    path = str(wav)
    if breakage == 'model_missing':
        speech.pipe = None
    elif breakage == 'no_audio':
        path = None
    elif breakage == 'model_raises':
        speech.pipe.transcribe = mock.Mock(side_effect=RuntimeError('boom'))
    else:
        speech.MAX_SECONDS = 0.1
    reply = speech.transcribe(path)
    shown, log = transcribe_through_main_app(reply)
    assert shown == reply
    log.assert_not_called()


def test_successful_transcription_is_counted_once():
    shown, log = transcribe_through_main_app('bawo ni')
    assert shown == 'bawo ni'
    log.assert_called_once_with('visitor-1', 'speech')


# ---------------- free-quota error is explained, not shown as "Translation failed" ----------------
class ZeroGPUQuotaExceeded(Exception):
    """Stand-in with the same class name as the spaces package's quota error."""


def translate_with(exc):
    app = load_app('aso-oke-app')
    with mock.patch.object(app, '_generate', side_effect=exc), mock.patch.object(app, 'log_usage') as log:
        return app, app.translate_en_yo('hello', 'visitor-1'), log


@pytest.mark.parametrize('exc', [
    ZeroGPUQuotaExceeded('You have exceeded your free ZeroGPU quota (60s requested vs. 20s left). Try again in 3:10:00'),
    gr.Error('You have exceeded your free ZeroGPU quota', title='ZeroGPU quota exceeded'),
    ZeroGPUQuotaExceeded('Space app has reached its GPU limit.'),
])
def test_quota_error_shows_limit_message_and_is_not_counted(exc):
    app, shown, log = translate_with(exc)
    assert shown == app.QUOTA_MSG
    assert 'daily limit' in shown and 'Translation failed' not in shown
    log.assert_not_called()


def test_other_failure_still_says_translation_failed():
    app, shown, log = translate_with(RuntimeError('boom'))
    assert 'Translation failed' in shown and shown != app.QUOTA_MSG
    log.assert_not_called()


def test_other_gradio_error_is_still_raised():
    app = load_app('aso-oke-app')
    with mock.patch.object(app, '_generate', side_effect=gr.Error('something else')):
        with pytest.raises(gr.Error):
            app.translate_en_yo('hello', 'v')


def test_translation_tab_tells_visitors_about_the_daily_limit():
    text = page_text(load_app('aso-oke-app'))
    assert 'daily limit' in text and 'Speech-to-text is not affected' in text


# ---------------- glossary keeps the canonical tone marks (Dec 5) ----------------
@pytest.mark.parametrize('model_output, expected', [
    ('Mo n gbé ní Íbàdàn.', 'Mo n gbé ní Ìbàdàn.'),     # wrong tone on the first letter
    ('Mo n gbé ní Ibadan.', 'Mo n gbé ní Ìbàdàn.'),     # no tone marks at all
    ('Mo n gbé ní Ìbàdàn.', 'Mo n gbé ní Ìbàdàn.'),     # already right: untouched
    ('Mo n gbé ní Ibadan', 'Mo n gbé ní Ìbàdàn'),
])
def test_glossary_puts_back_the_canonical_tones_for_yoruba_output(model_output, expected):
    app = load_app('aso-oke-app')
    assert app.apply_glossary('I live in Ibadan', model_output, to_yo=True) == expected


def test_glossary_does_not_touch_other_words_that_start_the_same_way():
    app = load_app('aso-oke-app')
    out = 'Mo rí Ibadanna.'                              # not the city
    assert app.apply_glossary('I live in Ibadan', out, to_yo=True) == out


def test_glossary_still_fixes_the_english_name_for_yoruba_source():
    app = load_app('aso-oke-app')
    assert app.apply_glossary('Mo n gbé ní Ìbàdàn', 'I live in ibadan', to_yo=False) == 'I live in ibadan'


# ---------------- speech call: time limit and reused client (Dec 5) ----------------
def call_speech_with(client_factory, **env):
    app = load_app('aso-oke-app', {'SPEECH_SPACE': 'someone/speech', **env})
    with mock.patch('gradio_client.Client', client_factory), mock.patch('gradio_client.handle_file', lambda p: p), \
            mock.patch.object(app, 'log_usage'), \
            mock.patch('huggingface_hub.HfApi.get_space_runtime',
                       mock.Mock(return_value=types.SimpleNamespace(stage='RUNNING_APP_STARTING'))):
        return app, [app.transcribe_audio('clip.wav', 'v') for _ in range(2)]


def test_speech_client_is_built_once_and_reused():
    factory = mock.Mock()
    factory.return_value.submit.return_value.result.return_value = 'bawo ni'
    _, shown = call_speech_with(factory)
    assert shown == ['bawo ni', 'bawo ni']
    assert factory.call_count == 1


def test_speech_wait_has_a_time_limit_and_shows_the_waking_message():
    factory = mock.Mock()
    job = factory.return_value.submit.return_value
    job.result.side_effect = TimeoutError()
    app, shown = call_speech_with(factory, SPEECH_TIMEOUT='7')
    job.result.assert_called_with(timeout=7.0)
    job.cancel.assert_called()
    assert all('waking up' in s for s in shown)
    assert factory.call_count == 2                 # a timed-out client is dropped, never retried within a request


def test_stale_reused_client_is_replaced_once_and_the_visitor_still_gets_text():
    stale, fresh = mock.Mock(), mock.Mock()
    stale.submit.return_value.result.side_effect = [ 'bawo ni', RuntimeError('connection closed') ]
    fresh.submit.return_value.result.return_value = 'ẹ ǹlẹ́'
    factory = mock.Mock(side_effect=[stale, fresh])
    _, shown = call_speech_with(factory)
    assert shown == ['bawo ni', 'ẹ ǹlẹ́']
    assert factory.call_count == 2


# ---------------- long text is split into sentences, not cut off (Dec 5) ----------------
OVERVIEW = (
    'The overview effect is a cognitive shift reported by astronauts viewing Earth from space. Seeing our planet '
    'suspended in a vast, dark void\u2014without visible political borders\u2014triggers an overwhelming sense of unity and '
    'fragility. Astronauts often describe a sudden realization that every human conflict, triumph, and history exists '
    'on a single, delicate sphere shielded only by a paper-thin atmosphere.\n\n'
    'This perspective fundamentally alters how spacefarers relate to humanity upon their return. Rather than '
    'identifying strictly with a specific nation, many develop a deep planetary consciousness, recognizing that human '
    'survival depends on collective stewardship. While few will ever orbit Earth, photographs like Earthrise and the '
    'Pale Blue Dot allow the rest of us to experience a fraction of this awe. Ultimately, the overview effect reminds '
    'us that despite our surface divisions, we are all crewmates traveling together on a remarkably rare oasis in the cosmos.')


def test_paragraph_is_split_into_every_sentence_in_order():
    app = load_app('aso-oke-app')
    paras = app.split_text(OVERVIEW)
    assert [len(p) for p in paras] == [3, 4]
    assert paras[1][-1].startswith('Ultimately,') and paras[1][-1].endswith('in the cosmos.')
    assert all(len(piece) <= app.PIECE_CHARS for p in paras for piece in p)


def test_whole_paragraph_comes_back_translated_sentence_by_sentence():
    app = load_app('aso-oke-app')
    seen = []

    def fake(texts, to_yo):
        seen.append(list(texts))
        return [t.upper() for t in texts]

    with mock.patch.object(app, '_generate', fake), mock.patch.object(app, 'log_usage'):
        shown = app.translate_en_yo(OVERVIEW, 'v')
    assert len(seen) == 1 and len(seen[0]) == 7                      # one GPU call, all seven sentences
    assert shown.split('\n\n')[0].startswith('THE OVERVIEW EFFECT IS')
    assert shown.endswith('REMARKABLY RARE OASIS IN THE COSMOS.')   # the end is no longer lost
    assert shown.count('\n\n') == 1


@pytest.mark.parametrize('text', [
    'Mr. Ade met Dr. Bola. They talked.',
    'See J. K. Rowling. She writes.',
])
def test_abbreviations_and_initials_do_not_split_a_sentence(text):
    app = load_app('aso-oke-app')
    assert len(app.split_text(text)[0]) == 2


def test_lowercase_typing_without_capitals_still_splits():
    app = load_app('aso-oke-app')
    assert len(app.split_text('bawo ni. mo wa daadaa. e se')[0]) == 3


def test_one_endless_sentence_is_cut_so_nothing_is_dropped():
    app = load_app('aso-oke-app')
    long = ', '.join(['word ' * 8] * 20)            # one sentence, no full stop, over 900 characters
    pieces = app.split_text(long)[0]
    assert len(pieces) > 1 and all(len(p) <= app.PIECE_CHARS for p in pieces)
    assert ' '.join(pieces).split() == long.split()      # no word lost
    nospace = app.split_text('x' * 700)[0]
    assert ''.join(nospace) == 'x' * 700


def test_glossary_is_applied_to_each_sentence_separately():
    app = load_app('aso-oke-app')
    with mock.patch.object(app, '_generate', lambda texts, to_yo: ['Mo wa ni Ibadan.'] * len(texts)), \
            mock.patch.object(app, 'log_usage'):
        shown = app.translate_en_yo('I like Ibadan. I live in Ibadan.', 'v')
    assert shown == 'Mo wa ni Ìbàdàn. Mo wa ni Ìbàdàn.'


def test_generate_translates_in_batches_and_returns_one_result_per_text():
    app = load_app('aso-oke-app')
    calls = []

    class Batch(dict):
        def to(self, _):
            return self

    class Tok:
        def convert_tokens_to_ids(self, _):
            return 7

        def __call__(self, texts, **kw):
            calls.append((len(texts), kw))
            return Batch(texts=texts)

        def batch_decode(self, ids, **_):
            return [f'{t}!' for t in ids]

    class Model:
        def generate(self, texts, **_):
            return texts

    with mock.patch.object(app, 'tok', {'en': Tok(), 'yo': Tok()}), mock.patch.object(app, 'model', Model()):
        out = app._generate([f's{i}' for i in range(19)], True)
    assert [c[0] for c in calls] == [8, 8, 3]
    assert out == [f's{i}!' for i in range(19)]
    assert calls[0][1]['truncation'] is True and calls[0][1]['padding'] is True
