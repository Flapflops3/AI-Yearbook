import sys,unittest
from pathlib import Path
import re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gpt-yearbook/scripts'))
from yearbook import render, apply_preferences
from peakdays import peakdays_html
from showcase import showcase
from edition import appearance
class Edition(unittest.TestCase):
 def sections(self,html):
    return re.findall(r'<section class="page ([^"]+)"[^>]*>(.*?)</section>',html,re.S)

 def assert_final_actions(self,html,last='archive'):
    key,content=self.sections(html)[-1]
    self.assertEqual(key,last)
    for marker in ('class="final-tools"','id="remix"','id="savefilm"','id="skipfilm"','class="tail"'):
        self.assertEqual(html.count(marker),1,marker)
        self.assertIn(marker,content)
    if last=='archive':
        self.assertNotIn('<section class="page closepage"',html)
        self.assertLess(content.rindex('class="specimen"'),content.index('class="final-tools"'))
    self.assertLess(content.index('class="final-tools"'),content.index('class="tail"'))

 def test_core(self):
    d,u,g=showcase()
    s,theme,n=render(d,tokens=u)
    self.assertEqual(n,10);self.assertEqual(theme,'orbit')
    sections=self.sections(s)
    self.assertEqual([key for key,_ in sections],'cover catchphrase echo usage rhythm peakdays footprints audit skills archive'.split())
    self.assertIn('class="lastline ',sections[1][1])
    self.assertIn(d['echoes']['short'][0]['text'],sections[1][1])
    self.assertIn('class="frames"',sections[2][1])
    self.assertIn(d['echoes']['long'][0]['text'].split('，')[0],sections[2][1])
    self.assert_final_actions(s)
    self.assertEqual(s.count('<button data-peak='),7)
    self.assertIn('data-layout="auto"',s[:200])
    self.assertIn('年度字图',s)
    self.assertNotIn('不代表执行次数',s)
 def test_sparse(self):
    d,u,g=showcase()
    minimal=dict(year=d['year'],offset=d['offset'],source='用量')
    s,_,n=render(minimal,tokens=u)
    self.assertEqual(n,10)
    self.assertNotIn('你最常发的一句话',s)
    self.assertNotIn('最常重复的长句',s)
    self.assertFalse({'echo','catchphrase'}.intersection(k for k,_ in self.sections(s)))
    self.assert_final_actions(s)
    self.assertIn('class="page supp-',s)
    cut,_,num=render(dict(minimal,note='只给了一段话'))
    self.assertLess(num,10)
    self.assertNotIn('class="page supp-',cut)
    self.assertNotIn('演示数据 · 虚构',cut)
    self.assert_final_actions(cut,'closepage')

 def test_gallery_closes_with_only_selected_works(self):
    d,u,_=showcase()
    pixel='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw=='
    gallery=[dict(title=f'插画{i}',caption='展览习作',kindlabel='海报',date=f'2026-03-0{i}',poster=pixel)
             for i in range(1,4)]
    # Even a stale caption cannot turn on the comparison without a selected pair.
    d.update(compare_title='旧对照',compare_note='未确认关系')
    s,_,n=render(d,tokens=u,gallery=gallery)
    self.assertEqual(n,10)
    self.assert_final_actions(s)
    self.assertEqual(self.sections(s)[-1][1].count('class="specimen"'),len(gallery))
    self.assertNotIn('class="pair"',s)
    self.assertNotIn('旧对照',s)
    self.assertNotIn('未确认关系',s)
    d['compare']=[0,2]
    selected,_,_=render(d,tokens=u,gallery=gallery)
    self.assert_final_actions(selected)
    self.assertIn('class="pair"',self.sections(selected)[-1][1])

 def test_one_phrase_type_does_not_create_the_other(self):
    for chosen,wanted,absent in [('short','catchphrase','echo'),('long','echo','catchphrase')]:
        with self.subTest(chosen=chosen):
            d,u,_=showcase()
            d['echoes']={chosen:d['echoes'][chosen]}
            s,_,_=render(d,tokens=u)
            order=[key for key,_ in self.sections(s)]
            self.assertEqual(order[:2],['cover',wanted])
            self.assertNotIn(absent,order)
            self.assert_final_actions(s)

 def test_mixed(self):
    d,u,g=showcase()
    d.update(stories=[dict(title=f'屏幕{i}',body='一件作品') for i in range(6)],messages=10,days=1,monthly=[0,0,10]+[0]*9,skills={'faq':2},daily={'2026-03-04':10})
    s,_,n=render(d,tokens=u)
    self.assertEqual(n,10)
    self.assertEqual([key for key,_ in self.sections(s)][:3],['cover','catchphrase','echo'])
    self.assert_final_actions(s)
    for text in ('你点名的 Skill','Codex 技能榜','最长连续 1 天','条用户消息','再来',*(f'屏幕{i}' for i in range(6))):
        self.assertIn(text,s)
 def test_adaptation(self):
    d,u,g=showcase()
    d.update(style_hints=['插画','暖色','活泼'])
    s,theme,n=render(d,tokens=u)
    self.assertEqual(theme,'orbit');self.assertEqual(n,10)
    self.assertIn('data-layout="auto"',s[:200])
    d.update(style_history=[dict(id=str(i),approved=True,lettering='playful',layout='poster') for i in (1,2)])
    s,_,_=render(d,tokens=u)
    self.assertIn('data-lettering="playful"',s[:200])
    self.assertIn('data-layout="poster"',s[:200])
    d.update(motion="still",button='quiet')
    pref=dict(year=d['year'],offset=d['offset'],colors={'浅色':8},fonts={'资源圆体':7,'站酷快乐体':3},layouts={'极简':5},motion={'渐显':8},buttons={'圆形按钮':2})
    th=apply_preferences(d,pref,'auto')
    self.assertEqual(th,'auto')
    self.assertEqual(appearance(d),dict(motion='still',button='quiet',layout='center',lettering='plain'))
 def test_calendar(self):
    d,u,_=showcase()
    u['projects'][0]['name']='<script>alert()</script>'
    for x in u['projects'][1:]:x['daily']={}
    s=peakdays_html(u)
    self.assertNotIn('<script>',s)
    peak=sum(sorted(u['daily'].values())[-7:])
    self.assertIn(f'{peak:,}',s)
    self.assertIn(f'{peak/u["total"]:.2%}',s)
    u['total']+=1
    with self.assertRaises(ValueError):peakdays_html(u)
    self.assertEqual(peakdays_html({}),"")
