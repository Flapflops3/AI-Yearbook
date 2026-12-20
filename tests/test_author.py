import json, tempfile, sys, unittest, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'gpt-yearbook'
sys.path.insert(0,str(root/'scripts'))
from author import bind, MARKER

class AuthorTest(unittest.TestCase):
 def test_no_layout_opinion(self):
    for page in ['<svg></svg>'+MARKER, '<canvas width=1000></canvas>'+MARKER+'<main lang="de"></main>']:
        result=bind(page,dict(n=36))
        self.assertEqual(result.replace('<script type="application/json" id="yearbook-data">{"n":36}</script>',MARKER),page)
 def test_untrusted_text(self):
    data=dict(a='</script><script>1</script><!--" & 中文')
    raw=bind(MARKER,data)
    self.assertEqual(raw.count('</script>'),1)
    self.assertEqual(json.loads(raw.split('>',1)[1].split('<')[0]),data)
 def test_missing_data(self):
    for m,d in [('',dict(a=1)),(MARKER*2,dict(a=1)),(MARKER,{}),(MARKER,dict(a=float('inf')))]:
        with self.assertRaises(ValueError):bind(m,d)
 def test_portable_export(self):
    with tempfile.TemporaryDirectory() as t:
        d=Path(t)
        src=d/'conversations.json'
        record=dict(id='private-id',messages=[dict(id='unique',role='user',content='我喜欢巨型字和大面积分屏',create_time='2026-01-09T03:00:00Z')])
        src.write_text(json.dumps([record]),encoding='utf8')
        base=[sys.executable,str(root/'generate.py'),str(src)]
        subprocess.run(base+['--facts-out',str(d/'facts.json')],check=True,capture_output=True)
        raw=(d/'facts.json').read_text(encoding='utf8')
        self.assertEqual(json.loads(raw)['messages'],1)
        self.assertIn('web',json.loads(raw))
        for word in ['private-id','大面积','我喜欢','art_direction','theme','layout','style','template','<html']:
            self.assertNotIn(word,raw)
        self.assertEqual(list(d.glob('*.html')),[])
        (d/'mine.html').write_text('<main></main>'+MARKER,encoding='utf8')
        exe=[sys.executable,str(root/'scripts/author.py'),'--page',str(d/'mine.html'),'--facts',str(d/'facts.json'),'--out',str(d/'done.html')]
        subprocess.run(exe,check=True,capture_output=True)
        self.assertNotEqual(subprocess.run(exe,capture_output=True).returncode,0)
        self.assertTrue((d/'done.html').read_text(encoding='utf8').startswith('<main></main><script type="application/json"'))
if __name__=='__main__':unittest.main()
