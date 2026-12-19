"""Read-only preflight. No install, download, or global configuration changes."""
import sys,json,shutil,hashlib,platform
from pathlib import Path

def inspect(root):
    manifest=json.loads((root/'assets/template-manifest.json').read_text(encoding='utf-8'))
    actual=hashlib.sha256((root/'assets/lesson.html').read_text(encoding='utf-8').encode('utf-8')).hexdigest()
    tools={name:shutil.which(name) for name in ('ffmpeg','ffprobe','pdftotext','tesseract','node')}
    dictionary_ok=all((root/'assets'/name).is_file() for name in ['offline-dictionary.json','dictionary-catalog.jsonl.gz','dictionary-source.json'])
    return {'python':platform.python_version(),'python_supported':sys.version_info>=(3,10),
        'system':platform.system(),'template_ok':actual==manifest['template_sha256'],
        'template_version':manifest['template_version'],'tools':tools,
        'audio_build_ready':bool(tools['ffprobe']),
        'dictionary_assets_ready':dictionary_ok,
        'audio_note':'不含听力的任务不需要ffmpeg/ffprobe；只检查本次所选板块。',
        'note':'This only checks tools and template. It does not validate AI account access, generation quality, browser behavior, or audio alignment. No software was installed.'}

if __name__=='__main__':
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
    result=inspect(Path(__file__).resolve().parents[1]);print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(0 if result['python_supported'] and result['template_ok'] and result['dictionary_assets_ready'] else 1)
