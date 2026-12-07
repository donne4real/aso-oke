"""Aso Oke speech Space (Nov 18, 2026). Meta's omniASR_LLM_1B as released, fp16, Yoruba (yor_Latn).
Exposes one endpoint, /transcribe (audio file in, text out), for the main Aso Oke Space to call.
Privacy: transcripts are never saved or logged. Gradio writes the audio to a temporary file; this code deletes it as
soon as the request ends, and delete_cache removes any upload that was never transcribed."""
import os
import time
import traceback

import gradio as gr
import soundfile as sf
import torch

MAX_SECONDS = 30.0
print('CUDA available:', torch.cuda.is_available(), flush=True)

LOAD_ERROR = None
pipe = None
try:
    from omnilingual_asr.models.inference.pipeline import ASRInferencePipeline
    t0 = time.time()
    pipe = ASRInferencePipeline(model_card='omniASR_LLM_1B', device='cuda', dtype=torch.float16)
    print(f'Model loaded in {time.time() - t0:.1f} s', flush=True)
except Exception:
    LOAD_ERROR = traceback.format_exc()
    print(LOAD_ERROR, flush=True)    # model/setup errors only, never user data


def transcribe(path):
    try:
        return _transcribe(path)
    finally:
        if path:
            try:
                os.remove(path)
            except FileNotFoundError:
                pass


def _transcribe(path):
    if pipe is None:
        return 'Speech model failed to load. / Ẹ̀rọ ìgbọ́hùn kò ṣiṣẹ́.'
    if not path:
        return 'No audio received. / Kò rí ohùn.'
    try:
        if sf.info(path).duration > MAX_SECONDS:
            return f'Audio too long (max {int(MAX_SECONDS)} seconds). / Ohùn náà gùn jù (ó pọ̀ jù ìṣẹ́jú-àáyá ọgbọ̀n).'
        return pipe.transcribe([path], batch_size=1, lang=['yor_Latn'])[0]
    except Exception:
        print('transcribe failed:', type(__import__('sys').exc_info()[1]).__name__, flush=True)
        return 'Transcription failed, please try again. / Ọ̀rọ̀ kíkọ kò ṣiṣẹ́, gbìyànjú lẹ́ẹ̀kan sí i.'


# every 5 minutes, delete uploads older than 10 minutes
with gr.Blocks(title='Aso Oke speech', delete_cache=(300, 600)) as demo:
    gr.Markdown('# Aso Oke speech-to-text\nYorùbá audio, 30 seconds or less.')
    aud = gr.Audio(sources=['upload', 'microphone'], type='filepath', label='Yorùbá audio')
    btn = gr.Button('Transcribe')
    out = gr.Textbox(label='Transcript', lines=5, show_copy_button=True)
    btn.click(transcribe, aud, out, api_name='transcribe')

demo.queue().launch(server_name='0.0.0.0', server_port=7860)
