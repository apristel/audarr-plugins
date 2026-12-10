"""LRCLIB lyrics provider for Audarr's JSON extension protocol."""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request


def run(request):
    if request.get('protocol') != 1 or request.get('action') != 'lyrics.lookup':
        raise ValueError('Unsupported lyrics request')
    track=request.get('track') or {}
    params={key:str(track.get(key) or '')[:300] for key in ('artist_name','track_name','album_name')}
    if not params['artist_name'] or not params['track_name']:raise ValueError('Artist and track title are required')
    duration=track.get('duration')
    if duration and 0<float(duration)<86400:params['duration']=str(round(float(duration)))
    url='https://lrclib.net/api/get?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={'User-Agent':'Audarr-Lyrics/0.1.0 (https://github.com/apristel/audarr-plugins)','Accept':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=20) as response:
            raw=response.read(250001)
    except urllib.error.HTTPError as error:
        if error.code==404:return {'protocol':1,'found':False,'source':'LRCLIB'}
        if error.code==429:raise ValueError('LRCLIB is busy. Wait a little before trying again.') from None
        raise ValueError('LRCLIB could not complete this lookup. Try again later.') from None
    if len(raw)>250000:raise ValueError('Lyrics response is too large')
    data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError('LRCLIB returned an invalid response')
    text=data.get('syncedLyrics') or data.get('plainLyrics') or ''
    if not isinstance(text,str) or len(text)>200000:raise ValueError('Invalid lyrics text')
    return {'protocol':1,'found':bool(text) or bool(data.get('instrumental')),'text':text,
            'synced':bool(data.get('syncedLyrics')),'instrumental':bool(data.get('instrumental')),'source':'LRCLIB'}


def main():
    try:
        raw=sys.stdin.buffer.read(65537)
        if len(raw)>65536:raise ValueError('Request too large')
        response=run(json.loads(raw));code=0
    except Exception as error:response={'protocol':1,'error':str(error)[:300]};code=1
    print(json.dumps(response,ensure_ascii=True));return code


if __name__=='__main__':raise SystemExit(main())
