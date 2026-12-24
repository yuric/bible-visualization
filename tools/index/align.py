"""Align the BSB translation tables to the verse text.
usage: python3 -I align.py          reads ../../data and sources/bsb_tables.tsv, writes cache/align.pkl
Every raw token (TOK in english.py, before hyphen splitting) gets the index of its table row or -1.
"""
import os,re,csv,pickle,difflib,collections
import sys; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from verses import verses
csv.field_size_limit(10**9)
TOK=re.compile(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*')
def main(tab,out):
    V,ref,names=verses()
    vix={f'{names[b]} {c}:{v}':i for i,(b,c,v) in enumerate(ref)}
    rows=[]; rv=[]; line={}; per=[[] for _ in V]; vid=None; unknown=collections.Counter()
    with open(tab,encoding='utf-8-sig',newline='') as f:
        r=csv.reader(f,delimiter='\t',quoting=csv.QUOTE_NONE); next(r)
        for ln,row in enumerate(r):
            if len(row)<19: continue
            if row[12].strip(): vid=vix.get(row[12].strip()); 
            if vid is None and row[12].strip(): unknown[row[12]]+=1
            if vid is None: continue
            s=('H'+row[10].strip()) if row[10].strip() else ('G'+row[11].strip() if row[11].strip() else '')
            e=row[18].strip()
            if not s and not e: continue
            k=len(rows); line[ln]=k; rows.append((s,row[7].strip(),row[4],row[8].strip(),e)); rv.append(vid)
            if e in('','-','. . .','vvv'): continue
            e=re.sub(r'<[^>]*>','',e).replace('vvv',' ')
            for w in TOK.findall(re.sub(r'[\[\]{}<>]','',e)): per[vid].append((w,k))
    A=[]; tot=hit=0; bad=[]
    for i,t in enumerate(V):
        T=[(m.group(),m.start()) for m in TOK.finditer(t)]; P=per[i]
        a=[w.lower() for w,_ in T]; b=[w.lower() for w,_ in P]; m=[-1]*len(T)
        if a==b: m=[k for _,k in P]
        else:
            sm=difflib.SequenceMatcher(None,a,b,autojunk=False)
            for op,i1,i2,j1,j2 in sm.get_opcodes():
                if op=='equal':
                    for x in range(i2-i1): m[i1+x]=P[j1+x][1]
                elif op=='replace' and i2-i1==j2-j1:
                    for x in range(i2-i1): m[i1+x]=P[j1+x][1]
            bad.append((i,sum(x<0 for x in m),[(op,a[i1:i2],b[j1:j2]) for op,i1,i2,j1,j2 in sm.get_opcodes() if op!='equal']))
        tot+=len(T); hit+=sum(x>=0 for x in m)
        A.append([(w,s,k) for (w,s),k in zip(T,m)])
    pickle.dump(dict(rows=rows,A=A,rv=rv,line=line),open(out,'wb'),protocol=4)
    print('rows',len(rows),'unknown verse ids',dict(unknown),'tokens',tot,'aligned',hit,round(hit/tot*100,3),'% verses not identical',len(bad))
    return bad,V
if __name__=='__main__':
    os.makedirs(HERE+'/cache',exist_ok=True); bad,V=main(HERE+'/sources/bsb_tables.tsv',HERE+'/cache/align.pkl')
    print(len(V)-len(bad),'verses match the table word for word;',len(bad),'needed a closer look')
