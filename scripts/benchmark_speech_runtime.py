"""Measure existing local ASR on public smoke clips; no accuracy generalisation."""
from pathlib import Path
import sys, time, json, os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from profit_engine.speech_api import decode_recording, model_path, runtime_options

handles=[]
try:
    import torch
    lib=Path(torch.__file__).resolve().parent/'lib'
    print('Torch',torch.__version__,'CUDA',torch.cuda.is_available(),'lib',lib,flush=True)
    if os.name=='nt' and lib.is_dir(): handles.append(os.add_dll_directory(str(lib)))
except ImportError: pass
from faster_whisper import WhisperModel
runtime_options()
ROOT=Path(__file__).resolve().parents[1]
device=sys.argv[1] if len(sys.argv)>1 else 'cpu'
results=[]
for language,file in [('si','sinhala-openslr52.flac'),('en','english-jfk.flac')]:
    try:
        audio=decode_recording((ROOT/'.runtime/voice-samples'/file).read_bytes())
        start=time.perf_counter()
        model=WhisperModel(str(model_path(language)),device=device,compute_type='int8_float16' if device=='cuda' else 'int8',cpu_threads=4,local_files_only=True)
        loaded=time.perf_counter()-start
        for attempt in range(2):
            start=time.perf_counter()
            segments,_=model.transcribe(audio,language=language,task='transcribe',beam_size=5,vad_filter=True,condition_on_previous_text=False)
            text=' '.join(segment.text.strip() for segment in segments)
            row=dict(language=language,device=device,load_seconds=round(loaded,3),attempt=attempt,inference_seconds=round(time.perf_counter()-start,3),text=text)
            results.append(row);print(json.dumps(row,ensure_ascii=True),flush=True)
        del model
    except Exception as error:
        results.append(dict(language=language,device=device,error=str(error)))
        print(json.dumps(results[-1]),flush=True)
(ROOT/'.runtime'/f'speech-runtime-{device}.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
