"""Box design: falls counted over an equal window (the first 75 steps, Design 2's step limit) for both designs, with the
paired Design 2 minus Design 1 difference and a 95% bootstrap interval over the 200 starts. Standard library only.
  /usr/bin/python3 scripts/rl/box_design_equal_window.py experiments/stage3-scaling"""
import json, random, sys
R=sys.argv[1]+'/box-design/results'; random.seed(1)
def pct(v,p): s=sorted(v); return s[int(round(p*(len(s)-1)))]
f75=lambda x: x['reason']=='fall' and x['steps']<=75
for s in ('cart','toward'):
    e1=json.load(open(R+'/scripted-d1-%s/episodes.json'%s)); e2=json.load(open(R+'/scripted-d2-%s/episodes.json'%s))
    for n in (4,5):
        def tab(E):
            t={}
            for x in E:
                if x['n_ducks']==n and x['mode']=='all': t.setdefault(x['id'],{})[x['noise']]=x
            return t
        t1,t2=tab(e1),tab(e2); ids=sorted(t1)
        d={i:sum(f75(t2[i][z])-f75(t1[i][z]) for z in ('clean','L2')) for i in ids}
        bs=[sum(d[random.choice(ids)] for _ in ids)/400 for _ in range(4000)]
        k1=sum(f75(t1[i][z]) for i in ids for z in ('clean','L2')); k2=sum(f75(t2[i][z]) for i in ids for z in ('clean','L2'))
        print(s,n,'falls by step 75: Design 1 %d/400 (%.1f%%), Design 2 %d/400 (%.1f%%); D2-D1 %.1f points, 95%% %.1f to %.1f'%(k1,k1/4,k2,k2/4,100*sum(d.values())/400,100*pct(bs,.025),100*pct(bs,.975)))
