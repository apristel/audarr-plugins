import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import urllib.error

ROOT=Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/name/'plugin.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
lyrics=load('lyrics');fingerprint=load('fingerprint')


class Providers(unittest.TestCase):
    def test_lyrics_sends_metadata_only_and_handles_timed_plain_and_instrumental(self):
        request={'protocol':1,'action':'lyrics.lookup','track':{'artist_name':'A & B','track_name':'Song','album_name':'Album','duration':120,'private':'never'}}
        for data in ({'syncedLyrics':'[00:01]Words'},{'plainLyrics':'Words'},{'instrumental':True}):
            with mock.patch.object(lyrics.urllib.request,'urlopen',return_value=io.BytesIO(json.dumps(data).encode())) as get:
                result=lyrics.run(request);self.assertTrue(result['found']);url=get.call_args.args[0].full_url
                self.assertTrue(url.startswith('https://lrclib.net/api/get?'));self.assertIn('duration=120',url);self.assertNotIn('private',url)
    def test_lyrics_404_is_a_normal_miss_and_oversized_response_is_rejected(self):
        request={'protocol':1,'action':'lyrics.lookup','track':{'artist_name':'A','track_name':'S'}}
        with mock.patch.object(lyrics.urllib.request,'urlopen',side_effect=urllib.error.HTTPError('url',404,'missing',None,None)):
            self.assertFalse(lyrics.run(request)['found'])
        with mock.patch.object(lyrics.urllib.request,'urlopen',return_value=io.BytesIO(b'x'*250001)):
            with self.assertRaisesRegex(ValueError,'too large'):lyrics.run(request)
    def test_fingerprint_uses_bounded_sample_and_cleans_it_without_touching_source(self):
        with tempfile.TemporaryDirectory() as folder:
            audio=Path(folder)/'song.flac';audio.write_bytes(b'original');commands=[];sample=None
            def run(args,**kwargs):
                nonlocal sample
                commands.append(args);self.assertNotIn('shell',kwargs)
                if args[0]=='ffmpeg':
                    sample=Path(args[-1]);sample.write_bytes(b'0'*64000);return mock.Mock(returncode=0)
                return mock.Mock(returncode=0,stdout=json.dumps({'track':{'title':'Song','subtitle':'Artist','sections':[{'metadata':[{'title':'Album','text':'Album'}]}]}}).encode())
            with mock.patch.object(fingerprint.subprocess,'run',side_effect=run):
                result=fingerprint.run({'protocol':1,'action':'audio.identify','path':str(audio),'duration':180,'tools':{'ffmpeg':'ffmpeg','songrec':'songrec'}})
            self.assertEqual(result['artist'],'Artist');self.assertEqual(result['album'],'Album');self.assertEqual(audio.read_bytes(),b'original')
            self.assertFalse(sample.exists());self.assertIn('12',commands[0]);self.assertEqual(commands[1][1],'audio-file-to-recognized-song')
    def test_fingerprint_reports_normal_no_match(self):
        with tempfile.TemporaryDirectory() as folder:
            audio=Path(folder)/'song.wav';audio.write_bytes(b'audio')
            def run(args,**kwargs):
                if args[0]=='ffmpeg':Path(args[-1]).write_bytes(b'0'*64000);return mock.Mock(returncode=0)
                return mock.Mock(returncode=0,stdout=b'{"matches":[]}')
            with mock.patch.object(fingerprint.subprocess,'run',side_effect=run):
                self.assertFalse(fingerprint.run({'protocol':1,'action':'audio.identify','path':str(audio),'tools':{'ffmpeg':'ffmpeg','songrec':'songrec'}})['found'])
    def test_builds_are_reproducible(self):
        spec=importlib.util.spec_from_file_location('build',ROOT/'build.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
        for plugin in ('lyrics','fingerprint'):self.assertEqual(build.build(plugin),build.build(plugin))


if __name__=='__main__':unittest.main()
