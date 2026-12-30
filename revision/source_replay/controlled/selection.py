from core import *
from aggregate import all_edges,save
def main():
 z=Study('products');z.initgold();A=eligible(z.p)
 x=pd.read_csv(R/'census_cases.csv.gz').query("panel=='notebook'");s=np.array([list(map(int,c.split())) for c in x.cycle])
 n=Counter(s.flatten());names=[];print('distinct unordered sets',len(set(tuple(sorted(c)) for c in s)))
 for i,a in enumerate(A):names.append(dict(index=i,brand=z.records[a]['brand'],type=z.records[a]['product_type'],times=n[i],grades=sum(z.mask[a])))
 save(names,'support')
 print(Counter((r['brand'],r['type']) for r in names if r['times']))
 rows=[]
 for key,ed in all_edges():
  if key[1:]!=('products','main','base','products_3'):continue
  panel=key[0]
  for j,k in enumerate(z.attrs):
   f=ed['flags'].str[j];net=(f=='L').astype(int)-(f=='G').astype(int)
   a=np.zeros((len(A),len(A)));a[ed.i,ed.j]=net
   b=a[s,np.roll(s,-1,axis=1)].sum(1);r=a[s[:,:,None],s[:,None,:]].sum((1,2))/4
   rows.append(dict(panel=panel,attribute=k,constrained=b.mean(),rewired=r.mean(),random=5*net.mean(),wiring=b.mean()-r.mean(),participants=r.mean()-5*net.mean()))
 save(rows,'selection_by_attribute')
if __name__=='__main__':main()
