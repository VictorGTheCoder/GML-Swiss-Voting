import pandas as pd,numpy as np,glob
m=pd.read_parquet(glob.glob('/tmp/claude-tool-results/**/*municipal_structured*.parquet',recursive=True)[0])
s=pd.read_parquet(glob.glob('/tmp/claude-tool-results/**/*swissvotes_clean*.parquet',recursive=True)[0])
p=pd.read_parquet('art/v296_replay/predictions.parquet')
ps={'plr':'p-fdp','pdc':'p-cvp','ps':'p-sps','udc':'p-svp','pev':'p-evp','verts':'p-gps','pvl':'p-glp','pbd':'p-bdp','centre':'p-mitte'}
s['vote_id']=s['vote_key'].astype(str)
rec=s.set_index('vote_id')[list(ps.values())].apply(pd.to_numeric,errors='coerce')
dirn=rec.map(lambda v:1.0 if v==1 else (-1.0 if v==2 else 0.0))
sh=m[['municipality_id','vote_id']+['party_share_'+k for k in ps]].copy()
sh['vote_id']=sh.vote_id.astype(str); sh['municipality_id']=sh.municipality_id.astype(str)
d=p.merge(sh,on=['municipality_id','vote_id'],how='left',validate='one_to_one')
A=np.zeros(len(d)); N=np.zeros(len(d)); 
for k,c in ps.items():
    di=d.vote_id.map(dirn[c]).fillna(0).values
    x=d['party_share_'+k].fillna(0).values
    A+=x*di; N+=x*np.abs(di)
d['A']=A; d['An']=np.where(N>0,A/np.where(N>0,N,1),0.0); d['N']=N
d['r']=d.yes_share-d.replay
d['w']=d.reference_weight.fillna(d.reference_weight.mean())
def cen(df,c): return df[c]-df.groupby('vote_id')[c].transform('mean')
d['rc']=cen(d,'r')
for f in ['A','An']: d[f+'c']=cen(d,f)
print('rows',len(d),'objects',d.vote_id.nunique())
for f in ['Ac','Anc']:
    print(f,'pooled corr with centered residual',round(np.corrcoef(d[f],d.rc)[0,1],3))
g=d.groupby('vote_id')
pc=g.apply(lambda x: np.corrcoef(x.Ac,x.rc)[0,1]); print('per-object corr median',round(pc.median(),3),'share>0',round((pc>0).mean(),2), 'n',len(pc))
pc2=g.apply(lambda x: np.corrcoef(x.Ac,x.yes_share)[0,1]); pc3=g.apply(lambda x: np.corrcoef(x.Ac,x.replay)[0,1])
print('corr(A, observed) median',round(pc2.median(),3),' corr(A, V2 pred) median',round(pc3.median(),3))
d.to_parquet('work/align.parquet')
