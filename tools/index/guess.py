"""First guess at a base form for each ordinary form: tagger lemma checked against spelling rules."""
import re
VOW='aeiou'
def cands(f):
    """dictionary forms this spelling could be a regular inflection of"""
    C=[]
    def add(x):
        if len(x)>=2 and x!=f and x not in C: C.append(x)
    if f.endswith('ies') and len(f)>4: add(f[:-3]+'y'); add(f[:-1])
    if f.endswith('ves'): add(f[:-3]+'f'); add(f[:-3]+'fe'); add(f[:-1])
    if f.endswith('es') and f[:-2].endswith(('s','x','z','ch','sh','o')): add(f[:-2]); add(f[:-1])
    if f.endswith('s') and not f.endswith(('ss','us','is')): add(f[:-1])
    if f.endswith('ied') and len(f)>4: add(f[:-3]+'y')
    if f.endswith('ed') and len(f)>3:
        s=f[:-2]; 
        if len(s)>2 and s[-1]==s[-2] and s[-1] not in 'aeiou': add(s[:-1])
        add(f[:-1]); add(s)
    if f.endswith('ing') and len(f)>4:
        s=f[:-3]
        if len(s)>2 and s[-1]==s[-2] and s[-1] not in 'aeiou': add(s[:-1])
        if f.endswith('ying') and len(f)==5: add(f[:-4]+'ie')
        add(s+'e'); add(s)
    return C
def guess(f,vocab,lem):
    """-> (base, how)"""
    C=cands(f)
    L=[l for l,_ in lem.most_common() if l]
    top=L[0] if L else ''
    if top and top!=f and top in C: return top,'lemma'
    if not C: return (top,'irr?') if top and top!=f else (f,'self')
    for l in L:
        if l in C: return l,'lemma2'
    inv=[c for c in C if c in vocab]
    if inv: return inv[0],'rule'
    return f,'unsure' if top==f else 'irr?'
