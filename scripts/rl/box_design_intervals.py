"""Box design: how well 10 runs pin down the rule's step limit and the missing-one speed ratio, and the paired Design 2 minus
Design 1 differences in falls and task success on whole episodes (95% bootstrap over the 200 starts). Standard library only.
  /usr/bin/python3 scripts/rl/box_design_intervals.py experiments/stage3-scaling"""
import json, math, random, statistics, sys
E=sys.argv[1]
R=E+'/box-design/results'
random.seed(0)
def pct(v,p): s=sorted(v); return s[min(len(s)-1,max(0,int(round(p*(len(s)-1)))))]
# 1. open-loop: t interval on the mean -> range of the rule limit; bootstrap of the missing-one ratio
ol=json.load(open(R+'/openloop.json'))
C={(c['n'],c['design'],c['mode']):c['speed_m_step_runs'] for c in ol['cells']}
print('== rule step limit over the 95% t interval of the all-duck mean (10 runs)')
for n,cfg in ((1,115),(2,130),(3,117),(4,135),(5,198)):
    v=C[(n,'design1','all')]; m=statistics.mean(v); h=2.262*statistics.stdev(v)/math.sqrt(10)
    print(n,'mean %.3f +- %.3f mm'%(m*1e3,h*1e3),'limit',math.ceil(1.3*0.6723/m),'range',math.ceil(1.3*0.6723/(m+h)),'to',math.ceil(1.3*0.6723/(m-h)),'config',cfg)
for n in (4,5):
    v=C[(n,'design2','all')]; m=statistics.mean(v); h=2.262*statistics.stdev(v)/math.sqrt(10)
    print(n,'design2 mean %.3f +- %.3f'%(m*1e3,h*1e3),'limit',math.ceil(1.3*0.6723/m),'range',math.ceil(1.3*0.6723/(m+h)),'to',math.ceil(1.3*0.6723/(m-h)))
print('== ratio fastest-missing-one / all, bootstrap over the 10 runs (paired by run index)')
for n,d,hm in ((4,'design1','hold_d'),(5,'design1','hold_e'),(4,'design2','hold_a'),(5,'design2','hold_e')):
    a=C[(n,d,'all')]; b=C[(n,d,hm)]
    bs=[]
    for _ in range(5000):
        idx=[random.randrange(10) for _ in range(10)]
        bs.append(sum(b[i] for i in idx)/sum(a[i] for i in idx))
    print(n,d,'ratio %.3f'%(sum(b)/sum(a)),'95%% %.3f to %.3f'%(pct(bs,.025),pct(bs,.975)),'share of resamples above 0.5: %.2f'%(sum(x>0.5 for x in bs)/len(bs)))
# 2. paired Design 1 vs Design 2 on the same check starts (cluster bootstrap over start ids)
print('== paired Design 2 minus Design 1, same starts (bootstrap over the 200 start ids, clean and L2 kept together)')
def load(f): return json.load(open(R+'/'+f+'/episodes.json'))
for s in ('cart','toward'):
    e1=load('scripted-d1-'+s); e2=load('scripted-d2-'+s)
    for n in (4,5):
        def tab(E):
            t={}
            for x in E:
                if x['n_ducks']==n and x['mode']=='all': t.setdefault(x['id'],{})[x['noise']]=x
            return t
        t1,t2=tab(e1),tab(e2); ids=sorted(t1); assert ids==sorted(t2) and len(ids)==200
        for name,f in (('falls',lambda x:any(x['fell'])),('task success',lambda x:x['success'])):
            d={i:sum(f(t2[i][z])-f(t1[i][z]) for z in ('clean','L2')) for i in ids}
            est=sum(d.values())/400
            bs=[]
            for _ in range(3000):
                bs.append(sum(d[random.choice(ids)] for _ in ids)/400)
            print(s,n,name,'D2-D1 %.1f points, 95%% %.1f to %.1f'%(100*est,100*pct(bs,.025),100*pct(bs,.975)))
