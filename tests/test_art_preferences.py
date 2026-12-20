"""Small synthetic opt-in and redaction checks. No real user input."""
import json, unittest, tempfile, sys, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'gpt-yearbook'/'scripts'
sys.path.insert(0,str(SCRIPTS))
from art_preferences import ArtPreferences
from web_stats import analyze

class ArtTests(unittest.TestCase):
    def test_requires_permission(self):
        for value in [False,1,"yes",None]:
            with self.assertRaises(ValueError):ArtPreferences(authorized=value)

    def test_mention_is_not_direction(self):
        a=ArtPreferences(authorized=True,review_names=True)
        for text in ('《星际牛仔》','我喜欢《分屏和大字》','我不喜欢《星际牛仔》的分屏','他说我喜欢铅笔线','我喜欢《蓝》片头的分屏吗？','喜欢大字 账号 123456','用户喜欢分屏','怎么画大字','请翻译我喜欢大字','我喜欢这个句子里的台词和大字'):
            a.add("C",None,text)
        self.assertEqual(a.evidence(),dict(art_direction={},support=[],private_review=[]))

    def test_dedup_and_ties(self):
        a=ArtPreferences(authorized=True)
        for _ in range(8):a.add('a',None,'我喜欢直角边框')
        a.add('b',None,'我想要大圆角')
        self.assertFalse(a.resolve())
        a.add('c',None,'用大圆角')
        self.assertEqual(a.resolve(),{'radius':24})

    def test_name_is_private(self):
        for review in [False,True]:
            a=ArtPreferences(authorized=True,review_names=review)
            a.add('c',None,'我喜欢《星际牛仔》片头的分屏和大字')
            self.assertEqual(a.resolve(),{'split':.86,'title_scale':1.26})
            saved=json.dumps(a.evidence(),ensure_ascii=False)
            self.assertEqual('星际牛仔' in saved,review)
            self.assertNotIn('我喜欢',saved)

    def test_chat_export(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'conversations.json'
            msgs=[dict(id=str(i),create_time='2026-10-03T01:23:00Z',role=r,content=c) for i,(r,c) in enumerate([
                ('user','请用《秘名》片头的分屏和大字'),('assistant','我喜欢大圆角')])]
            p.write_text(json.dumps([dict(id='a',messages=msgs)]),encoding='utf8')
            a=analyze([p],2026,'+08:00',personalize=True)
            self.assertNotIn('art_direction',a)
            b=analyze([p],2026,'+08:00',art_preferences=True)
            self.assertEqual(b['art_direction'],{'split':.86,'title_scale':1.26})
            self.assertNotIn('秘名',str(b))

    def test_codex_export_cutoff(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'rollout-demo.jsonl'
            out=Path(t)/'out.json'
            dt='2026-08-01T01:00:00Z'
            rows=[dict(timestamp=dt,type='session_meta',payload=dict(id='demo'))]
            for i,(ts,role,s) in enumerate([(dt,'user','我喜欢《未披露》片头的分屏'),(dt,'assistant','我喜欢大字'),('2026-11-12T02:00:00Z','user','请用大圆角')]):
                rows.append(dict(timestamp=ts,type='response_item',payload=dict(type='message',role=role,id='m'+str(i),content=[dict(type='input_text',text=s)])))
            p.write_text('\n'.join(map(json.dumps,rows)),encoding='utf8')
            cmd=[sys.executable,str(SCRIPTS/'art_preferences.py'),'--sessions',t,'--out',str(out),'--year','2026','--offset=+08:00','--before','2026-09-01T00:00:00Z']
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertFalse(out.exists())
            r=subprocess.run(cmd+['--allow-art-preferences'],capture_output=True)
            self.assertEqual(r.returncode,0,r.stderr)
            e=json.loads(out.read_text(encoding='utf8'))
            self.assertEqual(e['art_direction'],{'split':.86})
            self.assertNotIn('未披露',str(e))
if __name__=='__main__':unittest.main()
