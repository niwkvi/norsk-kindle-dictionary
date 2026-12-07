import tarfile
from collections import defaultdict
import json

def text(o):
    chunks=o.get('content','').split('$')
    acc=chunks[0]
    for i,tail in enumerate(chunks[1:]):
        a=(o.get('items') or [])
        acc+=(inline(a[i]) if i<len(a) else '')+tail
    return ' '.join(acc.split())

def inline(a):
    t=a.get('type_')
    if t=='article_ref': return '/'.join(l.get('lemma','') for l in a.get('lemmas',[]) if isinstance(l,dict))
    if t in ('pronunciation_guide','quote_inset'): return text(a)
    if t=='fraction': return str(a.get('numerator',''))+'/'+str(a.get('denominator',''))
    if t in ('entity','language','domain'):
        k=a.get('id','')
        return {'e_l':'eller lignende','o_l':'og lignende','dvs':'det vil si','bl_a':'blant annet','f_eks':'for eksempel','e_a':'eller annet','m_m':'med mer','o_s_v':'og så videre'}.get(k,k.replace('_','. '))
    return a.get('text') or a.get('lemma') or ''

def senses(nodes):
    for node in nodes:
        els=node.get('elements',[])
        words=[text(i) for i in els if i.get('type_')=='explanation']
        examples=[text(i.get('quote') or {}) for i in els if i.get('type_')=='example']
        words=[i for i in words if i]
        if words: yield ('; '.join(words),next((e for e in examples if e and len(e)<=200),''))
        yield from senses([e for e in els if e.get('type_')=='definition'])

def subs(node):
    if isinstance(node,dict):
        if node.get('type_')=='sub_article':
            yield node.get('article') or {}
        else:
            for v in node.values(): yield from subs(v)
    elif isinstance(node,list):
        for v in node: yield from subs(v)

def official_load(data_dir,defs,lookup,norm,ok,flabel=None,form_label=None):
    OFF={}; phrases={}; reports={}
    pos={'NOUN':'noun','ADJ':'adj','VERB':'verb','ADV':'adv','PRON':'pron','DET':'det','PROPN':'name','ADP':'prep','PREP':'prep','NUM':'num','CCONJ':'conj','SCONJ':'conj','INTJ':'intj','ABBR':'abbrev'}
    for c, a in [('nb','bm'),('nn','nn')]:
        O=OFF[c]=defaultdict(dict); P=phrases[c]=defaultdict(dict); D=defs[c]; L=lookup[c]; before=set(D); ids=set(); exp=set(); formset=set()
        with tarfile.open(data_dir / (a+'-uib.tar.gz'),'r|gz') as tar:
            for m in tar:
                if not m.isfile() or not m.name.endswith('.json'): continue
                ar=json.load(tar.extractfile(m))
                b=ar.get('body') or {}; aid=ar.get('article_id'); ns=b.get('definitions') or []; sn=list(dict.fromkeys(senses(ns)))
                for obj in ar.get('lemmas',[]):
                    w=norm(obj.get('lemma') or '')
                    if not ok(w): continue
                    pi=[p for p in obj.get('paradigm_info',[]) if p.get('to') is None]
                    t=next((p['tags'][0] for p in pi if p.get('tags')),'')
                    p=pos.get(t,t.lower())
                    if not p:
                        p=next(iter(D.get(w,{})),'')
                    if sn:
                        ids.add(aid); slot=O[w].setdefault(p,{}); slot.setdefault(aid,sn)
                        D[w].setdefault(p,{})
                        for pat in pi:
                            for ff in pat.get('inflection',[]):
                                fw=norm(ff.get('word_form') or '')
                                if ok(fw) and fw!=w:
                                    L[fw].add((w,p)); formset.add(fw)
                                    if flabel is not None: flabel[c].setdefault((fw,w,p),form_label(ff.get('tags') or [],p))
                    for sub in subs(ns):
                        ss=list(dict.fromkeys(senses((sub.get('body') or {}).get('definitions') or [])))
                        if not ss: continue
                        for lm in sub.get('lemmas',[]):
                            expr=norm(lm.get('lemma') or '')
                            if not ok(expr) or ' ' not in expr: continue
                            P[w].setdefault(expr,ss)
                            exp.add(expr)
                            if expr!=w:
                                ep='phrase'
                                D[expr].setdefault(ep,{})
                                O[expr].setdefault(ep,{})[sub.get('article_id') or aid]=ss
        reports[c]={'official_articles':len(ids),'new_headwords':len(set(D)-before),'idioms':len(exp),'official_forms':len(formset)}
        print(c,reports[c],flush=True)
    return OFF,phrases,reports
