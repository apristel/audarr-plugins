"""Identify a bounded audio sample using Audarr's existing FFmpeg/SongRec runtimes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(request):
    if request.get('protocol')!=1 or request.get('action')!='audio.identify':raise ValueError('Unsupported fingerprint request')
    path=request.get('path');tools=request.get('tools') or {}
    if not isinstance(path,str) or not os.path.isabs(path) or not os.path.isfile(path):raise ValueError('Audio file is unavailable')
    if not tools.get('ffmpeg') or not tools.get('songrec'):raise ValueError('FFmpeg and SongRec must be available to Audarr')
    flags={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
    duration=float(request.get('duration') or 0)
    offset=min(20,max(0,duration/3)) if duration else 0
    with tempfile.TemporaryDirectory(prefix='audarr-fingerprint-') as temporary:
        sample=str(Path(temporary)/'sample.wav')
        decoded=subprocess.run([tools['ffmpeg'],'-nostdin','-hide_banner','-loglevel','error','-threads','1',
            '-protocol_whitelist','file,pipe','-ss',str(offset),'-i',path,'-t','12','-vn','-ac','1','-ar','16000','-y',sample],
            capture_output=True,timeout=25,**flags)
        if decoded.returncode or not os.path.isfile(sample) or os.path.getsize(sample)<32000:
            raise ValueError('The audio sample could not be decoded')
        result=subprocess.run([tools['songrec'],'audio-file-to-recognized-song',sample],capture_output=True,timeout=35,**flags)
    if result.returncode:raise ValueError('The recognition service could not be reached. Try again later.')
    if len(result.stdout)>1000000:raise ValueError('Recognition response is too large')
    data=json.loads(result.stdout)
    if not isinstance(data,dict):raise ValueError('Invalid recognition response')
    track=data.get('track')
    if not isinstance(track,dict):
        if data.get('matches')==[]:return {'protocol':1,'found':False,'source':'SongRec / Shazam'}
        raise ValueError('Invalid recognition response')
    label=lambda value:value.strip()[:300] if isinstance(value,str) else ''
    artist,title=label(track.get('subtitle')),label(track.get('title'))
    album=next((label(item.get('text')) for section in track.get('sections') or [] if isinstance(section,dict)
                for item in section.get('metadata') or [] if isinstance(item,dict) and str(item.get('title','')).lower()=='album'),'')
    return {'protocol':1,'found':bool(artist and title),'artist':artist,'title':title,'album':album,'source':'SongRec / Shazam'}


def main():
    try:
        raw=sys.stdin.buffer.read(65537)
        if len(raw)>65536:raise ValueError('Request too large')
        response=run(json.loads(raw));code=0
    except Exception as error:response={'protocol':1,'error':str(error)[:300]};code=1
    print(json.dumps(response,ensure_ascii=True));return code


if __name__=='__main__':raise SystemExit(main())
