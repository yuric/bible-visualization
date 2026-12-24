"""The English text as the page has it: verses, their places (book, chapter, verse) and the names of the books."""
import os,json,gzip
DATA=os.path.dirname(os.path.abspath(__file__))+'/../../data'
def verses():
    B=json.load(open(DATA+'/data.json',encoding='utf8'))['books']; V=gzip.open(DATA+'/text.gz').read().decode().split('\n')
    ref=[(b,c+1,v+1) for b,x in enumerate(B) for c,n in enumerate(x['c']) for v in range(n)]; assert len(ref)==len(V)
    return V,ref,[x['r'] for x in B]
