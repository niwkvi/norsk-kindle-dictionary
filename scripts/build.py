import argparse
import io
import json
import unicodedata
import zipfile
from collections import defaultdict
from html import escape as h
from pathlib import Path
from ordbokene import official_load

parser = argparse.ArgumentParser(description="Build Kindle dictionary sources from Norwegian lexicons.")
parser.add_argument("--data-dir", type=Path, default=Path("data"))
parser.add_argument("--out-dir", type=Path, default=Path("build"))
args = parser.parse_args()
inputs = ("nb.jsonl", "nn.jsonl", "ordbank.zip", "bm-uib.tar.gz", "nn-uib.tar.gz")
missing = [str(args.data_dir / name) for name in inputs if not (args.data_dir / name).is_file()]
if missing:
    parser.error("missing inputs: " + ", ".join(missing))

def norm(s): return unicodedata.normalize('NFC',s.strip())
def ok(s): return 0<len(s)<=100 and len(s.encode())<=125 and any(c.isalpha() for c in s) and not any(c in s for c in '\n\r\t')
labels={'adj':'adjective','adv':'adverb','name':'proper noun','prep':'preposition','conj':'conjunction','pron':'pronoun','det':'determiner','intj':'interjection','num':'numeral'}
lookup={}; defs={}
for code in ('nb','nn'):
  D=defs[code]=defaultdict(dict)
  L=lookup[code]=defaultdict(set)
  for line in (args.data_dir / (code+'.jsonl')).open(encoding='utf-8'):
    x=json.loads(line)
    w=norm(x['word']); p=x.get('pos','')
    if not ok(w): continue
    for s in x.get('senses',[]):
      gl=(s.get('glosses') or [''])[-1].strip()
      refs=s.get('form_of') or s.get('alt_of') or []
      for t in refs:
        lemma=norm(t.get('word',''))
        if ok(lemma) and lemma!=w: L[w].add((lemma,p))
      if not gl or s.get('form_of') or 'form-of' in s.get('tags',[]) or 'no-gloss' in s.get('tags',[]) or gl=='(This entry is a translation hub.)': continue
      t=[i.replace('-',' ') for i in s.get('tags',[]) if i in ('informal','colloquial','figurative','archaic','dated','slang','dialectal','vulgar','rare')]
      ex=next(((i.get('text'),i.get('english')) for i in s.get('examples',[]) if i.get('text') and i.get('english') and len(i['text'])<150 and len(i['english'])<170),None)
      D[w].setdefault(p,{}).setdefault(gl,(t,ex))
    if p in D.get(w,{}):
      for f in x.get('forms',[]):
        form=norm(f.get('form',''))
        if form!=w and ok(form) and not ({'table-tags','class','inflection-template','error-unrecognized-form'}&set(f.get('tags',[]))): L[form].add((w,p))
  print(code,'headwords',len(D),flush=True)
m={'NOUN':'noun','ADJ':'adj','VERB':'verb','ADV':'adv','PRON':'pron','DET':'det','PROPN':'name','ADP':'prep','NUM':'num'}
with zipfile.ZipFile(args.data_dir / 'ordbank.zip') as z, z.open(z.namelist()[0]) as ff:
 for line in io.TextIOWrapper(ff,encoding='utf-8'):
  a=line.rstrip('\n').split('\t')
  if len(a)<6: continue
  w,f,p=norm(a[1]),norm(a[3]),m.get(a[4],'')
  if f!=w and p in defs['nb'].get(w,{}) and ok(f): lookup['nb'][f].add((w,p))
# Handwritten clarification for a missing high-frequency sense, and shortlist
# common irregular readings before rarer homographs.
defs['nb']['forbehold']['noun'] = {
 'reservation; qualification; proviso': ([], ('Vi går videre med ett forbehold.', 'We will proceed with one reservation.')),
 'med forbehold om: subject to; with the proviso that': ([], None)}
for form in ('forbeholdet','forbeholdene','forbeholda'):
 lookup['nb'][form].add(('forbehold','noun'))
priority={'var':['være','vere','vera'],'gjekk':['gå'],'kjem':['kome','koma','komme','komma'],'ikkje':['ikkje'],'husa':['hus'],'skjønte':['skjønne','skjøne']}
OFF,PHRASES,OFFSTATS=official_load(args.data_dir,defs,lookup,norm,ok)
def refs(c,w):
 D=defs[c]
 result=[(w,p) for p in D.get(w,{})]
 rank=priority.get(w,[])
 result+=sorted(((l,p) for l,p in lookup[c].get(w,()) if l!=w and p in D.get(l,{})),key=lambda lp:(rank.index(lp[0]) if lp[0] in rank else len(rank),lp))
 return result
header='''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:idx="http://www.mobipocket.com/idx" xmlns:mbp="http://www.mobipocket.com"><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8"/><title>Dictionary</title></head><body>'''
def write(name, lang, codes):
  folder=args.out_dir / name;folder.mkdir(parents=True,exist_ok=True)
  title='Bokmål + Nynorsk • English & Norwegian v2' if lang=='nb' else 'Nynorsk • English & Norwegian v2'
  keys=sorted(set().union(*(set(defs[c])|set(lookup[c]) for c in codes)),key=lambda x:(x.casefold(),x))
  chunks=[]; count=0; report={}; f=None
  for w in keys:
    groups={c:refs(c,w) for c in codes}
    if not any(groups.values()): continue
    if count%4500==0:
      if f: f.write('</mbp:frameset></body></html>');f.close()
      filename=f'words{len(chunks)}.xhtml';chunks.append(filename)
      f=(folder/filename).open('w',encoding='utf-8');f.write(header+'<mbp:frameset>\n')
    f.write(f'<idx:entry name="default" scriptable="yes" spell="yes"><idx:orth value="{h(w)}"><b>{h(w)}</b></idx:orth>')
    for c,items in groups.items():
      if not items: continue
      f.write(f'<p><b>{"Bokmål" if c=="nb" else "Nynorsk"}</b></p>')
      for lemma,p in items[:16]:
        f.write(f'<p><b>{h(lemma)}</b> <i>{h(labels.get(p,p))}</i><br/>')
        for i,(gl,(tags,ex)) in enumerate(list(defs[c][lemma][p].items())[:16 if lemma==w else 6],1):
          f.write(f'{i}. '+(f'<i>({h(", ".join(tags))})</i> ' if tags else '')+h(gl)+'<br/>')
          if i==1 and ex and lemma==w: f.write(f'<i>{h(ex[0])}</i> — {h(ex[1])}<br/>')
        f.write('</p>')
        official=[(aid,sn) for aid,sn in OFF[c].get(lemma,{}).get(p,{}).items()]
        if official:
          f.write(f'<p><i>{"Bokmålsordboka" if c=="nb" else "Nynorskordboka"}</i><br/>')
          for aid,sn in official[:10 if lemma==w else 4]:
            for gl,ex in sn[:15 if lemma==w else 4]:
              f.write(h(gl)+'<br/>')
              if ex and lemma==w: f.write('<i>'+h(ex)+'</i><br/>')
          f.write('</p>')
      if PHRASES[c].get(w):
        f.write('<p><i>Faste uttrykk</i><br/>')
        for expr,ss in list(PHRASES[c][w].items())[:32]:
          f.write('<b>'+h(expr)+'</b>: '+h('; '.join(g for g,e in ss[:4]))+'<br/>')
        f.write('</p>')
    f.write('</idx:entry><mbp:pagebreak/>\n');count+=1
    if w in {'skjønte','gjekk','husa','ikkje','forbehold','underbygde','var','vår','kjem','sjølve','augneblink','kjærleik','vesentleg','tilsynelatende'}: report[w]=groups
  f.write('</mbp:frameset></body></html>');f.close()
  about='''<h1>Norwegian → English and Norwegian</h1><p>Official Norwegian definitions, examples, expressions and inflections: Bokmålsordboka/Nynorskordboka, Universitetet i Bergen og Språkrådet, <a href="https://ordbokene.no/">ordbøkene.no</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Changes: abridged rendering, merging with English Wiktionary, repackaging and search index. For full articles visit the original site.</p><p>English glosses and examples are adapted from English Wiktionary contributors (1 October 2026 dump), extracted by Wiktextract via Kaikki.org; released under CC BY-SA 4.0. Changes: selection, part-of-speech grouping, shortened inflection entries and reformatting for Kindle.</p><p>Source and attribution: <a href="https://en.wiktionary.org/">English Wiktionary</a>; for each base word, use its Wiktionary page history for contributors. <a href="https://kaikki.org/">Kaikki.org</a>. <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p><p>Additional Bokmål morphology: Norsk ordbank – Bokmål, 15 September 2026, National Library of Norway, Språkrådet and University of Bergen, distributed by Språkbanken, CC BY 4.0. Forms are matched by lemma and part of speech. <a href="https://data.norge.no/en/datasets/cb7ac132-60a4-39f8-84ee-fd8cac1a1cb0/norsk-ordbank-bokmal-2005">Dataset</a>; <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.</p>'''
  (folder/'about.xhtml').write_text(header+about+'</body></html>',encoding='utf-8')
  (folder/'dict.opf').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<package version="2.0" xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{h(title)}</dc:title><dc:creator>Wiktionary contributors</dc:creator><dc:language>{lang}</dc:language><dc:identifier id="BookId">nat-no-en-2026-{lang}-2</dc:identifier><x-metadata><DictionaryInLanguage>{lang}</DictionaryInLanguage><DictionaryOutLanguage>en</DictionaryOutLanguage><DefaultLookupIndex>default</DefaultLookupIndex></x-metadata></metadata><manifest><item id="about" href="about.xhtml" media-type="application/xhtml+xml"/>{''.join(f'<item id="d{i}" href="{n}" media-type="application/xhtml+xml"/>' for i,n in enumerate(chunks))}</manifest><spine><itemref idref="about"/>{''.join(f'<itemref idref="d{i}"/>' for i in range(len(chunks)))}</spine><guide><reference type="index" title="Dictionary" href="{chunks[0]}"/><reference type="toc" title="About" href="about.xhtml"/></guide></package>''',encoding='utf-8')
  (folder/'stats.json').write_text(json.dumps({'keys':count,'sample':report,'official':OFFSTATS},ensure_ascii=False,indent=2),encoding='utf-8')
  print(name,count,report,flush=True)
write('mixed-v2','nb',('nb','nn'))
write('nynorsk-v2','nn',('nn',))
