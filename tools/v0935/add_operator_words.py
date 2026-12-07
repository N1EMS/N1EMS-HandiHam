import re,tempfile
from pathlib import Path
import generate_voice as g
words=['RADIO','SOUND','DISPLAY','VOICE','PROMPTS']
for name in ('clear','compact','minimum'):
 p=Path(__file__).with_name(f'voice_{name}.inc');s=p.read_text()
 rate=int(re.search(r'HH_CLIP_RATE (\d+)u',s)[1])
 n=len(re.findall(r'static const uint8_t hh_w\d+\[\]',s))
 existing=set(re.findall(r'\{"([^"]+)",\d+\}',s))
 need=[w for w in words if w not in existing]
 if not need: continue
 g.words[:]=need;g.spoken[:]=[w.lower() for w in need]
 with tempfile.TemporaryDirectory() as td:
  q=Path(td)/'add.inc';g.generate(q,rate);a=q.read_text()
  arrays=re.findall(r'static const uint8_t hh_w\d+\[\]=\{.*?\};',a,re.S)
  newarrays='\n'.join(re.sub(r'hh_w(\d+)',lambda m:f'hh_w{int(m[1])+n}',ar) for ar in arrays)+'\n'
  s=s.replace('static const struct { const uint8_t *data;',newarrays+'static const struct { const uint8_t *data;',1)
  pos=s.index('\n};',s.index('hh_clips[]'))
  s=s[:pos].rstrip().rstrip(',')+',\n'+',\n'.join(f'{{hh_w{i},sizeof hh_w{i}}}' for i in range(n,n+len(need)))+s[pos:]
  pos=s.index('\n};',s.index('hh_words[]'))
  s=s[:pos].rstrip().rstrip(',')+',\n'+',\n'.join(f'{{"{w}",{i}}}' for i,w in enumerate(need,n))+s[pos:]
  p.write_text(s)
