"""Actual local warmup/upload timing for public smoke clips; not ASR accuracy."""
from pathlib import Path
import json,time,requests
ROOT=Path(__file__).resolve().parents[1]
base='http://127.0.0.1:8000/api/speech'
results=[]
for language,name in [('si','sinhala-openslr52.flac'),('en','english-jfk.flac')]:
    start=time.perf_counter()
    warm=requests.post(base+'/warmup',params={'language':language},timeout=120)
    warm.raise_for_status()
    load=time.perf_counter()-start
    response=requests.post(base+'/transcribe',params={'language':language},data=(ROOT/'.runtime/voice-samples'/name).read_bytes(),headers={'content-type':'audio/flac'},timeout=120)
    response.raise_for_status()
    data=response.json()
    data['warmup_seconds']=round(load,3)
    results.append(data)
    print(json.dumps(data,ensure_ascii=True),flush=True)
(ROOT/'.runtime/voice-http-final.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
