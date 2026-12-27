"""導入された写しが、タグの中身と同じか。写しの中の相対リンクがすべて開けるか。"""
import os,re,subprocess,sys
from urllib.parse import unquote
P,tag=sys.argv[1:3]
roots={'claude':lambda n,v:f'{P}/claude/plugins/cache/bitzskills/{n}/{v}','codex':lambda n,v:f'{P}/codex/plugins/cache/bitzskills/{n}/{v}','agy':lambda n,v:f'{P}/agyhome/.gemini/config/plugins/{n}'}
g=lambda *a: subprocess.run(['git','-C',f'{P}/work',*a],capture_output=True,check=True).stdout
import json
for cli,where in roots.items():
    for n in ('bitz-core','bitz-sdd','bitz-quality','bitz-github'):
        v=json.loads(g('show',f'{tag}:plugins/{n}/plugin.json'))['version']; d=where(n,v)
        if not os.path.isdir(d): print(cli,n,v,'ない'); continue
        want={x[len(f'plugins/{n}/'):] for x in g('ls-tree','-r','-z','--name-only',tag,f'plugins/{n}/').decode().split('\0') if x}
        have={os.path.relpath(f'{a}/{f}',d) for a,_,fs in os.walk(d) for f in fs}
        diff=[f for f in want&have if open(f'{d}/{f}','rb').read()!=g('show',f'{tag}:plugins/{n}/{f}')]
        broken=[]
        for f in have:
            if f.endswith('.md') and not f.startswith('spec/'):
                for t in re.findall(r'\]\(([^)\s]+)\)',open(f'{d}/{f}',encoding='utf-8').read()):
                    t=unquote(t.split('#')[0])
                    if t and not re.match('[a-z]+:',t):
                        q=os.path.realpath(os.path.join(os.path.dirname(f'{d}/{f}'),t))
                        if not os.path.exists(q) or not q.startswith(os.path.realpath(d)+'/'): broken.append((f,t))
        print(cli,n,v,'足りない',sorted(want-have)[:4],len(want-have),'余分',sorted(have-want)[:4],'違う',diff[:3],'切れたリンク',broken[:3])
