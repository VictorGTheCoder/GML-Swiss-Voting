import pandas as pd,numpy as np
d=pd.read_parquet('work/align.parquet')
d['vote_date']=pd.to_datetime(d.vote_date)
objs=d.groupby('vote_id').vote_date.first().sort_values()
G={v:g for v,g in d.groupby('vote_id')}
def shift_to(p,w,target):
    lo,hi=-1,1
    for _ in range(60):
        mid=(lo+hi)/2; t=np.average(np.clip(p+mid,0,1),weights=w)
        if t<target: lo=mid
        else: hi=mid
    return np.clip(p+(lo+hi)/2,0,1)
def mae(v,beta,feat):
    g=G[v]; x=g[feat].values; 
    p=g.replay.values+beta*x
    p=shift_to(p,g.w.values,np.average(g.replay.values,weights=g.w.values))
    return np.abs(p-g.yes_share.values).mean()*100
base=np.mean([mae(v,0,'Ac') for v in objs.index]); print('baseline',round(base,4))
for feat in ['Ac','Anc']:
    # in-sample best beta
    grid=np.linspace(0,0.3,13)
    ins=[(b,np.mean([mae(v,b,feat) for v in objs.index])) for b in grid]
    print(feat,'in-sample (all objects) best',min(ins,key=lambda t:t[1]), ' grid',[round(a[1],3) for a in ins[::2]])
    # chronological: choose beta on past dates only
    K=8; res=[];betas=[]
    dates=sorted(objs.unique())
    for dt in dates:
        past=[v for v in objs.index if objs[v]<dt]
        cur=[v for v in objs.index if objs[v]==dt]
        if len(past)<K: b=0.0
        else:
            sc=[(bb,np.mean([mae(v,bb,feat) for v in past])) for bb in grid]; b=min(sc,key=lambda t:t[1])[0]
        betas.append(b); res+= [mae(v,b,feat) for v in cur]
    # compare with baseline on same objects
    print(feat,'chronological MAE (all 66, beta=0 in warmup)',round(np.mean(res),4),'betas used',sorted(set(np.round(betas,3))))
