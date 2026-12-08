#!/usr/bin/env python3
"""Local media transcription and platform download; no automatic cloud upload."""
import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path.home() / 'Documents' / 'video-transcripts'
MODELS = {'accurate': 'mlx-community/whisper-large-v3-mlx',
          'balanced': 'mlx-community/whisper-large-v3-turbo',
          'fast': 'mlx-community/whisper-small-mlx'}


def model_path(mode='accurate'):
    cache = Path.home() / '.cache/huggingface/hub' / ('models--' + MODELS[mode].replace('/', '--')) / 'snapshots'
    paths = sorted(p for p in cache.glob('*') if (p / 'config.json').is_file() and
                   any((p / n).is_file() for n in ['weights.npz', 'weights.safetensors']))
    if not paths:
        raise RuntimeError(f'本地模型 {MODELS[mode]} 不完整；请先安装，或显式选择 --model fast，不自动降级。')
    return str(paths[-1])


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def make_job(label):
    slug = re.sub(r'[^\w\-\u4e00-\u9fff]+', '-', label).strip('-')[:60] or 'media'
    ROOT.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime('%Y-%m-%d-') + slug + '-', dir=ROOT))


def transcribe(args):
    source = Path(args.file).expanduser().resolve(strict=True)
    job = Path(args.output).expanduser().resolve() if args.output else make_job(source.stem)
    out = job / 'transcript'
    out.mkdir(parents=True, exist_ok=True)
    for name in ['out.txt', 'result.json', 'out.srt']:
        if (out / name).exists():
            raise RuntimeError(f'拒绝覆盖已有转写：{out / name}；请指定新输出目录。')
    model = model_path(args.model)
    # ffmpeg produces one-channel 16kHz PCM; passing arrays avoids PATH assumptions.
    import numpy as np
    with tempfile.TemporaryDirectory(prefix='video-transcript-audio-') as td:
        pcm = Path(td) / 'audio.f32'
        subprocess.run([ffmpeg(), '-hide_banner', '-loglevel', 'error', '-nostdin', '-i', str(source),
                        '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', str(pcm)], check=True)
        audio = np.fromfile(pcm, dtype=np.float32)
    if not len(audio):
        raise RuntimeError('音轨为空，不能转写。')
    import mlx_whisper
    kwargs = {} if args.language == 'auto' else {'language': args.language}
    terms = Path(args.terms_file).read_text(encoding='utf-8').strip() if args.terms_file else ''
    if len(terms) > 600:
        raise RuntimeError('术语表请限制为 600 字符以内，仅提供相关词汇。')
    prompt = ('以下是普通话口语的简体中文逐字稿，使用中文标点。' if args.language == 'zh' else '')
    if terms:
        prompt += ' 相关词汇：' + terms
    result = mlx_whisper.transcribe(audio, path_or_hf_repo=model, verbose=None,
        initial_prompt=prompt or None, temperature=(0.0, 0.2, 0.4, 0.6), condition_on_previous_text=False, word_timestamps=True,
        **kwargs)
    result['decoding'] = {'temperature': [0.0, 0.2, 0.4, 0.6], 'condition_on_previous_text': False, 'word_timestamps': True, 'initial_prompt': prompt}
    review = []
    for seg in result.get('segments', []):
        reasons = []
        if seg.get('avg_logprob', 0) < -0.65: reasons.append('分段识别概率偏低')
        if seg.get('compression_ratio', 0) > 2.4: reasons.append('疑似重复文本')
        if any(w.get('probability', 1) < 0.5 for w in seg.get('words', [])): reasons.append('含低置信度词')
        if reasons: review.append({'start': seg['start'], 'end': seg['end'], 'text': seg['text'], 'reasons': reasons, 'low_confidence_words': [{'word': w['word'], 'start': w['start'], 'end': w['end'], 'probability': w.get('probability')} for w in seg.get('words', []) if w.get('probability', 1) < 0.5]})
    save(out / 'review.json', {'note': '启发式复核提示，不是准确率评分；未标记片段也可能有错。', 'segments': review})
    result['source'] = str(source)
    result['engine'] = 'mlx-whisper'
    result['model'] = model
    result['audio_duration_seconds'] = len(audio) / 16000
    result['transcribed_at'] = datetime.datetime.now().astimezone().isoformat()
    save(out / 'result.json', result)
    save(out / 'proofreading.json', {'status': 'pending', 'required': True, 'scope': '全文术语、同音字、数字与专有名词核对', 'unresolved': []})
    transcript = result.get('text', '').strip()
    (out / 'out.txt').write_text(transcript + '\n', encoding='utf-8')
    def stamp(t):
        ms = round(float(t) * 1000)
        return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'
    segments = result.get('segments', [])
    (out / 'out.srt').write_text('\n\n'.join(f"{i}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text'].strip()}" for i, s in enumerate(segments, 1)) + '\n', encoding='utf-8')
    if not transcript:
        raise RuntimeError(f'未识别出语音，诊断已保存到 {out}；不可宣称转写成功。')
    print(json.dumps({'ok': True, 'output': str(out), 'duration': result['audio_duration_seconds'], 'characters': len(transcript), 'review_segments': len(review), 'quality_status': 'proofreading_required', 'next_step': '默认必须完成全文术语及同音字校对，生成 clean.txt、clean.srt、corrections.json 和 proofreading.json 后再交付'}, ensure_ascii=False))


def download(args):
    from yt_dlp import YoutubeDL
    match = re.search(r'https?://[^\s<>"“”]+', args.url)
    if not match:
        raise RuntimeError('分享文案中没有 http(s) 链接。')
    url = match.group().rstrip('，。；）)')
    # yt-dlp's generic extractor resolves platform short-link redirects.
    job = Path(args.output).expanduser().resolve() if args.output else make_job('download')
    raw = job / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    opts = {'outtmpl': str(raw / '%(id)s.%(ext)s'), 'noplaylist': True,
            'writeinfojson': True, 'format': 'best', 'ffmpeg_location': ffmpeg(),
            'retries': 2, 'socket_timeout': 30, 'nooverwrites': True}
    if args.cookies:
        opts['cookiefile'] = str(Path(args.cookies).expanduser().resolve(strict=True))
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        path = Path(ydl.prepare_filename(info))
    if not path.is_file() or not path.stat().st_size:
        raise RuntimeError('下载器未产生非空媒体文件。')
    print(json.dumps({'ok': True, 'file': str(path), 'job': str(job), 'title': info.get('title')}, ensure_ascii=False))


def doctor(_):
    import importlib.util
    report = {'python': sys.executable, 'output_root': str(ROOT), 'lark_cli': shutil.which('lark-cli')}
    for module in ['numpy', 'yt_dlp', 'imageio_ffmpeg', 'mlx_whisper']:
        report[module] = importlib.util.find_spec(module) is not None
    report['ffmpeg'] = ffmpeg()
    subprocess.run([report['ffmpeg'], '-version'], check=True, stdout=subprocess.DEVNULL)
    report['model'] = model_path()
    print(json.dumps(report, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('doctor').set_defaults(func=doctor)
    p = subs.add_parser('transcribe')
    p.add_argument('file'); p.add_argument('--output'); p.add_argument('--language', default='zh')
    p.add_argument('--model', choices=MODELS, default='accurate')
    p.add_argument('--terms-file', help='UTF-8 相关术语表，不要放预期转写句子')
    p.set_defaults(func=transcribe)
    p = subs.add_parser('download')
    p.add_argument('url'); p.add_argument('--output'); p.add_argument('--cookies')
    p.set_defaults(func=download)
    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
