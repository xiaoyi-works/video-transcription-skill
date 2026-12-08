#!/usr/bin/env python3
"""Apply evidence-backed, segment-scoped transcript edits without changing ASR originals."""
import argparse,json
from pathlib import Path

def stamp(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('transcript_dir');ap.add_argument('edits_json');ap.add_argument('--output-dir');a=ap.parse_args()
    root=Path(a.transcript_dir);r=json.loads((root/'result.json').read_text());edits=json.loads(Path(a.edits_json).read_text())
    dest=Path(a.output_dir) if a.output_dir else root
    dest.mkdir(parents=True,exist_ok=True)
    for n in ['clean.txt','clean.srt','corrections.json']:
        if (dest/n).exists():raise ValueError(f'拒绝覆盖 {dest/n}')
    segments=[dict(s) for s in r['segments']];audit=[]
    for e in edits:
        s=segments[e['segment_index']]
        if not e.get('evidence') or not e.get('old') or not e.get('new'):raise ValueError('每条修改必须有原文、新文和证据')
        if s['text'].count(e['old'])!=1:raise ValueError('原文在指定分段中必须唯一；请提供更完整的上下文')
        s['text']=s['text'].replace(e['old'],e['new'],1)
        audit.append({**e,'start':s['start'],'end':s['end']})
    (dest/'clean.txt').write_text('\n'.join(s['text'].strip() for s in segments)+'\n')
    (dest/'clean.srt').write_text('\n\n'.join(f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text'].strip()}" for i,s in enumerate(segments,1))+'\n')
    (dest/'corrections.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    print(json.dumps({'applied':len(audit),'output':str(dest)},ensure_ascii=False))
if __name__=='__main__':main()
