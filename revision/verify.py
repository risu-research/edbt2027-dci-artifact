"""Recalculate paper comparisons from the numerical case ledgers."""
from pathlib import Path
import csv, hashlib, subprocess, sys
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parent
def require(test, label):
    if not test:
        raise ValueError(label)
def equal(x,y,label):
    np.testing.assert_allclose(x,y,rtol=1e-10,atol=1e-10,equal_nan=True,err_msg=label)
def load(name):return pd.read_csv(R/'tables'/f'{name}.csv')
def data(name):return pd.read_csv(R/'data'/name)
def one(df,**kw):
    for k,v in kw.items():df=df[df[k]==v]
    require(len(df)==1,f'Expected one row for {kw}')
    return df.iloc[0]
def verify_manifest():
    listed={}
    for line in (R/'SHA256SUMS').read_text().splitlines():
        h,name=line.split('  ',1)
        require(name not in listed and not Path(name).is_absolute() and '..' not in Path(name).parts,'manifest path')
        listed[name]=h
    files={p.relative_to(R).as_posix() for p in R.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts}
    require(set(listed)==files,'manifest inventory')
    for name,h in listed.items():require(hashlib.sha256((R/name).read_bytes()).hexdigest()==h,name)
    print('PASS manifest',len(listed),flush=True)
def main():
    require(__debug__,'Run Python with assertions enabled.')
    verify_manifest()
    for name in ['rates.csv','models.csv']:require((R/'data'/name).is_file(),name)
    subprocess.run([sys.executable,'-B',str(R/'data/recompute.py')],check=True)
    c=data('cycles.csv.gz'); n=data('matcher.csv.gz'); models=data('models.csv')
    require(len(c)==28000 and len(n)==4660,'case totals')
    require(not c.duplicated(['pop','stream','k','id']).any(),'cycle keys')
    require(not n.duplicated(['pop','method','contrast','emit','component']).any(),'matcher keys')
    require(not models.duplicated(['domain','system','context','emit','model']).any(),'model keys')
    for _,r in load('controlled').iterrows():
        p=r.domain; z=c[(c['pop']==p)&(c.stream=='random')]
        require(len(z)==3000 and set(z.k)=={5,10,15,20,25,30},p)
        require((z.groupby('k').size()==500).all(),p+' per size')
        require((z.N==r.N).all() and (z.before==r.correct).all(),p+' baseline')
        require((z.L>=0).all() and (z.G>=0).all() and (z.C>=z.L+z.G).all() and (z.DCI>=z.C).all() and (z.N>=z.C).all(),p+' counts')
        for k in ['DCI','C','L','G','Sun','anchored']:equal(z[k].sum(),r[k],p+k)
        net=z.L-z.G
        equal(net.sum(),r.net,p+' net')
        equal(100*net.mean()/r.N,r.mean_pp,p+' mean')
        for k,num in [('C_DCI',r.C),('L_DCI',r.L),('G_DCI',r.G),('net_DCI',r.net)]:equal(num/r.DCI,r[k],p+k)
        for k,num in [('L_C',r.L),('G_C',r.G),('net_C',r.net)]:equal(num/r.C,r[k],p+k)
        rules=load('rule_totals');rules=rules[rules['pop']==p]
        attrs=load('attr_total');attrs=attrs[attrs['pop']==p]
        for k in ['DCI','C','L','G','K','W','net']:equal(rules[k].sum(),r[k],p+' rules '+k);equal(attrs[k].sum(),r[k],p+' attributes '+k)
        for rule,q in attrs.groupby('rule'):
            w=one(rules,rule=rule)
            for k in ['opportunities','DCI','C','L','G','K','W','net']:equal(q[k].sum(),w[k],p+rule+k)
    print('PASS Table 5 and full fusion-rule breakdown')
    count=0
    for _,r in load('native').iterrows():
        z=n[(n['pop']==r.domain)&(n.method==r.system)&(n.contrast=='R'+r.context)&(n.emit==0)]
        a=z[(z.changed==1)|((z.contrast=='RF')&(z.outside>0))]
        require(len(a)==r.active and a.block.nunique()==r.blocks,r.domain+' active')
        for k,field in [('FP','FP'),('FN','FN'),('split','splits'),('merge','merges'),('D','D'),('C','C'),('L','L'),('G','G'),('anchored','A'),('after','hits'),('Sun','S'),('lost','lost'),('gained','gained')]:equal(z[k].sum(),r[field],r.domain+' '+k)
        equal(z.L.sum()-z.G.sum(),r.net,r.domain+' net')
        equal(2*z.TP.sum()/(2*z.TP.sum()+z.FP.sum()+z.FN.sum()),r.F1,r.domain+' F1')
        if pd.isna(r.MAE_D):require(r.domain=='papers' and r.system=='P1' and len(a)==2,'unfitted comparison');continue
        for model,k in [('mean','MAE_mean'),('Sun','MAE_Sun'),('D','MAE_D'),('record','MAE_record'),('joint','MAE_joint')]:
            m=one(models,domain=r.domain,system=r.system,context='R'+r.context,emit=0,model=model)
            equal(m.MAE,r[k],r.domain+' '+model)
        if r.context=='P':
            require(r.MAE_D<r.MAE_Sun,r.domain+' D versus Sun');count+=1
    require(count==11,'projected comparisons');print('PASS Table 4, 11 projected comparisons')
    pred=load('prediction')
    for p in c['pop'].unique():
        for key,model in [('structure','size'),('Sun','Sun'),('anchored','aligned'),('records','record'),('count_rate','rate'),('count','D'),('records_count','joint')]:
            a=one(pred,domain=p,model=key);b=one(models,domain=p,system='cycle',context='test',emit=0,model=model)
            equal(a.MAE,b.MAE,p+key)
        v=one(load('increment'),domain=p,base='records',plus='records_count')
        equal(one(pred,domain=p,model='records').MAE-one(pred,domain=p,model='records_count').MAE,v.improvement,p+' increment')
    print('PASS Table 6 primary models')
    e=load('extremes'); s=load('strata'); base=load('controlled')
    require(len(e)==48 and len(s)==24,'screen sizes')
    for _,r in s.iterrows():
        lo=one(e,domain=r.domain,k=r.k,side='lo');hi=one(e,domain=r.domain,k=r.k,side='hi')
        require(lo.D<=hi.D,'exposure order')
        for k in ['starF1','pairF1','B3','CEAF']:equal(lo[k],hi[k],r.domain+k)
        N=one(base,domain=r.domain).N
        equal((lo.hits-hi.hits)*100/N,r.rerun_pp,r.domain+' gap')
    require((s.rerun_pp>0).sum()==22 and (s.rerun_pp<0).sum()==2,'screen signs')
    print('PASS Table 2 selected extrema and structural scores')
    w=load('companies_witness');f=load('companies_witness_cells')
    require(len(w)==2 and len(f)==6,'witness count')
    require(set(w.iloc[0].cycle.split())==set(w.iloc[1].cycle.split()) and len(set(w.iloc[0].cycle.split()))==5,'witness participants')
    before=[]
    for _,r in w.iterrows():
        z=f[f.assignment==r.assignment].sort_values('position')
        require(len(z)==3 and z.position.is_unique and set(z.attribute)=={'city'},'cell positions')
        before.append(list(zip(z.position,z.before)))
        require(r.D==r.C==r.Sun==r.anchored==3,'cell and record counts')
        require((z.before>z.after).sum()==r.L and (z.before<z.after).sum()==r.G,'transitions')
        require(r.net==r.L-r.G and r.after==393-r.net,'accuracy')
    require(before[0]==before[1] and set(w.after)=={392,394},'opposite outcomes')
    print('PASS exact-position Companies witness')
    census=load('census'); selection=load('selection_by_attribute')
    equal(census.same_participants-census.unrestricted,census.participant_component,'participant component')
    equal(census.feasible-census.same_participants,census.wiring_component,'wiring component')
    equal(census.participant_component+census.wiring_component,census.total_difference,'total difference')
    for panel,q in selection.groupby('panel'):
        row=one(census,panel=panel,metric='net')
        for x,y in [('constrained','feasible'),('rewired','same_participants'),('random','unrestricted'),('wiring','wiring_component'),('participants','participant_component')]:
            equal(q[x].sum(),row[y],panel+' '+x)
    row=one(census,panel='notebook',metric='net')
    require([round(row[x],3) for x in ('feasible','same_participants','unrestricted')]==[7.411,7.416,2.933],'reported Products similarity comparison')
    print('PASS similar-record summary and participant decomposition')
if __name__=='__main__':main()
