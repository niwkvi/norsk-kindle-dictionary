"""Build Kindle dictionary sources (OPF + XHTML) for Norwegian to English."""
import argparse
import bz2
import io
import json
import re
import unicodedata
import zipfile
from collections import defaultdict
from html import escape as h
from pathlib import Path

from ordbokene import official_load

parser = argparse.ArgumentParser(description="Build Kindle dictionary sources from Norwegian lexicons.")
parser.add_argument("--data-dir", type=Path, default=Path("data"))
parser.add_argument("--out-dir", type=Path, default=Path("build"))
parser.add_argument("--min-freq", type=int, default=20,
                    help="corpus frequency, summed over all forms, before an unlisted compound gets entries")
args = parser.parse_args()
inputs = ("nb.jsonl", "nn.jsonl", "ordbank.zip", "bm-uib.tar.gz", "nn-uib.tar.gz")
missing = [str(args.data_dir / name) for name in inputs if not (args.data_dir / name).is_file()]
if missing:
    parser.error("missing inputs: " + ", ".join(missing))

AUTHOR = "niwkvi"
TITLES = {"nb": "Norwegian–English by niwkvi", "nn": "Nynorsk–English by niwkvi"}
CONTENT_POS = {"noun", "verb", "adj"}
LABELS = {"adj": "adjective", "adv": "adverb", "name": "proper noun", "prep": "preposition",
          "conj": "conjunction", "pron": "pronoun", "det": "determiner", "intj": "interjection",
          "num": "numeral", "phrase": "expression", "abbrev": "abbreviation"}
GENDER = {"masculine": "m", "feminine": "f", "neuter": "n"}
USAGE = ("informal", "colloquial", "figurative", "archaic", "dated", "slang", "dialectal", "vulgar", "rare")


def norm(s):
    return unicodedata.normalize("NFC", s.strip())


def ok(s):
    return (0 < len(s) <= 100 and s[0] not in "*(" and len(s.encode()) <= 125 and any(c.isalpha() for c in s)
            and not any(c in s for c in "\n\r\t"))


# ---------- grammatical labels for inflected forms ----------
TAG_WORDS = {"definite": "definite", "indefinite": "indefinite", "singular": "singular", "plural": "plural",
             "neuter": "neuter", "comparative": "comparative", "superlative": "superlative",
             "present": "present", "past": "past", "participle": "participle", "passive": "passive",
             "imperative": "imperative", "infinitive": "infinitive",
             "Def": "definite", "Ind": "indefinite", "Sing": "singular", "Plur": "plural", "Neuter": "neuter",
             "Cmp": "comparative", "Comp": "comparative", "Sup": "superlative", "Pres": "present",
             "Past": "past", "Imp": "imperative", "Inf": "infinitive", "Pass": "passive", "<SPass>": "passive",
             "<PerfPart>": "past participle", "<PresPart>": "present participle",
             "Perf": "past participle", "Part": "participle"}
TAG_ORDER = ["definite", "indefinite", "neuter", "singular", "plural", "comparative", "superlative",
             "present participle", "past participle", "present", "past", "participle", "passive",
             "imperative", "infinitive"]


def form_label(tags, pos):
    words = {TAG_WORDS[t] for t in tags if t in TAG_WORDS}
    if "past participle" in words or "present participle" in words:
        words -= {"past", "present", "participle"}
    if pos == "adj" and words & {"comparative", "superlative"}:
        words -= {"singular", "plural"}
    if pos == "verb":  # participle agreement is noise in a lookup popup
        words -= {"definite", "indefinite", "singular", "plural", "neuter"} if words & {
            "past participle", "present participle"} else set()
    label = " ".join(w for w in TAG_ORDER if w in words)
    return label + " tense" if label in ("present", "past") else label


# ---------- English Wiktionary (Kaikki) ----------
lookup = {}   # code -> form -> {(lemma, pos)}
defs = {}     # code -> lemma -> pos -> {gloss: (usage tags, example or None)}
gender = {}   # code -> (lemma, pos) -> "m/f"
flabel = {}   # code -> (form, lemma, pos) -> "definite plural"
for code in ("nb", "nn"):
    D = defs[code] = defaultdict(dict)
    L = lookup[code] = defaultdict(set)
    G = gender[code] = {}
    F = flabel[code] = {}
    for line in (args.data_dir / (code + ".jsonl")).open(encoding="utf-8"):
        x = json.loads(line)
        w = norm(x["word"]); p = x.get("pos", "")
        if not ok(w):
            continue
        genders = set()
        for s in x.get("senses", []):
            tags = s.get("tags", [])
            genders |= {GENDER[t] for t in tags if t in GENDER}
            gl = (s.get("glosses") or [""])[-1].strip()
            for t in s.get("form_of") or s.get("alt_of") or []:
                lemma = norm(t.get("word", ""))
                if ok(lemma) and lemma != w:
                    L[w].add((lemma, p))
                    if s.get("form_of"):
                        F.setdefault((w, lemma, p), form_label(tags, p))
            if (not gl or s.get("form_of") or "form-of" in tags or "no-gloss" in tags
                    or gl == "(This entry is a translation hub.)"):
                continue
            if p == "noun" and gl[:2] in ("a ", "A "):
                gl = gl[2:]
            elif p == "noun" and gl[:3] in ("an ", "An "):
                gl = gl[3:]
            gl = gl.rstrip(".") if gl.count(".") == 1 else gl
            if gl.startswith("To "):   # "To play" but keep "December", "Christmas"
                gl = "t" + gl[1:]
            usage = [t.replace("-", " ") for t in tags if t in USAGE]
            ex = next(((e["text"], e.get("translation") or e.get("english")) for e in s.get("examples", [])
                       if e.get("text") and (e.get("translation") or e.get("english"))
                       and len(e["text"]) < 150 and len(e.get("translation") or e.get("english")) < 170), None)
            D[w].setdefault(p, {}).setdefault(gl, (usage, ex))
        if genders and p == "noun":
            G[(w, p)] = "/".join(g for g in "mfn" if g in genders)
        if p in D.get(w, {}):
            for f in x.get("forms", []):
                form = norm(f.get("form", ""))
                ftags = set(f.get("tags", []))
                if form != w and ok(form) and not ({"table-tags", "class", "inflection-template",
                                                    "error-unrecognized-form"} & ftags):
                    L[form].add((w, p))
                    F.setdefault((form, w, p), form_label(ftags, p))
    print(code, "headwords", len(D), flush=True)

# ---------- Norsk ordbank: Bokmål full forms and compound segmentation ----------
UPOS = {"NOUN": "noun", "ADJ": "adj", "VERB": "verb", "ADV": "adv", "PRON": "pron", "DET": "det",
        "PROPN": "name", "ADP": "prep", "NUM": "num"}
segmentation = {}               # lemma -> ["jul", "e", "fest"]
with zipfile.ZipFile(args.data_dir / "ordbank.zip") as z, z.open(z.namelist()[0]) as ff:
    for line in io.TextIOWrapper(ff, encoding="utf-8"):
        a = line.rstrip("\n").split("\t")
        if len(a) < 6 or a[0].startswith("#"):
            continue
        w, f, p = norm(a[1]), norm(a[3]), UPOS.get(a[4], "")
        if a[2] and "+" in a[2] and w not in segmentation:
            segmentation[w] = [norm(part) for part in a[2].split("+") if part.strip()]
        if f != w and p in defs["nb"].get(w, {}) and ok(f):
            lookup["nb"][f].add((w, p))
            flabel["nb"].setdefault((f, w, p), form_label(a[5].split(), p))

# A missing high-frequency sense, and common irregular readings before rarer homographs.
defs["nb"]["forbehold"]["noun"] = {
    "reservation; qualification; proviso": ([], ("Vi går videre med ett forbehold.",
                                                 "We will proceed with one reservation.")),
    "med forbehold om: subject to; with the proviso that": ([], None)}
for form, label in (("forbeholdet", "definite singular"), ("forbeholdene", "definite plural"),
                    ("forbeholda", "definite plural")):
    lookup["nb"][form].add(("forbehold", "noun"))
    flabel["nb"][(form, "forbehold", "noun")] = label
priority = {"var": ["være", "vere", "vera"], "gjekk": ["gå"], "kjem": ["kome", "koma", "komme", "komma"],
            "ikkje": ["ikkje"], "husa": ["hus"], "skjønte": ["skjønne", "skjøne"]}

OFF, PHRASES, OFFSTATS = official_load(args.data_dir, defs, lookup, norm, ok, flabel, form_label)

# English Wiktionary translation tables, reversed: "scary" lists skummel, so skummel gets "scary".
reverse = {"nb": defaultdict(dict), "nn": defaultdict(dict)}   # code -> (word, pos) -> {english: [count, sense]}
reverse_file = args.data_dir / "en-no-translations.tsv"
if reverse_file.is_file():
    for line in reverse_file.open(encoding="utf-8"):
        row = line.rstrip("\n").split("\t")
        if len(row) < 4:
            continue
        c, word, en, p = row[0], norm(row[1]), row[2].strip(), row[3]
        sense = row[4].strip() if len(row) > 4 else ""
        if c in reverse and ok(word) and en:
            entry = reverse[c][(word, p)].setdefault(en, [0, ""])
            entry[0] += 1
            entry[1] = entry[1] or sense
    print("reverse translations", {c: len(v) for c, v in reverse.items()}, flush=True)


english_freq = {}   # English word -> count in Tatoeba sentences, filled below


def reverse_glosses(c, lemma, p):
    """Most-cited English words first, then the commoner word: scary before dire."""
    counts = reverse[c].get((lemma, p)) or (reverse["nb"].get((lemma, p)) if c == "nn" else None) or {}
    ranked = sorted(counts, key=lambda en: (-counts[en][0], -english_freq.get(en.casefold(), 0), en.casefold()))
    # Each English word is its own sense, with the meaning the table gives: "brake (to bruise and crush)".
    return [(f"{en} ({counts[en][1]})" if counts[en][1] and len(counts[en][1]) <= 50 and counts[en][1].casefold() != en.casefold()
             else en, ([], None)) for en in ranked[:4]]


REDIRECT = re.compile(
    r"^(?:alternative form|alternative spelling|synonym|form removed with the spelling reform|e-infinitive form"
    r"|a-infinitive form|eye dialect spelling|pronunciation spelling|obsolete spelling|obsolete typography"
    r"|misspelling|superseded spelling|alternative letter-case form|clipping|abbreviation|initialism|nonstandard spelling)"
    r" of (?:2005; superseded by |1938; superseded by )?(.+?)(?: \(“(.+?)”\))?(?: \([^“]*\))?\.?$")


def english(c, lemma, p, depth=0):
    """English senses [(gloss, (usage, example))]; "alternative form of X" becomes X's meaning."""
    out, seen = [], set()
    for gl, (usage, ex) in defs[c].get(lemma, {}).get(p, {}).items():
        m = REDIRECT.match(gl)
        if m:
            target, quoted = m.group(1).strip(), m.group(2)
            if quoted:
                resolved = [(quoted, (usage, ex))]
            elif depth < 2:
                resolved = english(c, target, p, depth + 1) or next(
                    (english(c, target, q, depth + 1) for q in defs[c].get(target, {}) if english(c, target, q, depth + 1)), [])
                resolved = resolved[:2]
            else:
                resolved = []
            if resolved and target != lemma:
                first, (u, e) = resolved[0]
                resolved[0] = (f"{first} (= {target})", (u or usage, e or ex))
            else:
                resolved = [(f"= {target}", (usage, ex))]
        else:
            resolved = [(gl, (usage, ex))]
        for g, rest in resolved:
            if g not in seen:
                seen.add(g)
                out.append((g, rest))
    return out or reverse_glosses(c, lemma, p)


def has_english(c, lemma):
    return any(english(c, lemma, p) for p in defs[c][lemma]) if lemma in defs[c] else False


def short_gloss(c, lemma):
    """First English gloss of a word, trimmed for a one-line compound breakdown."""
    for p in ("noun", "verb", "adj", "adv", "num", "prep"):
        for gl, _ in english(c, lemma, p):
            gl = gl.split(";")[0].split(" (")[0].split(", ")[0].strip()
            if gl and not gl.startswith("="):
                return gl[:40]
    return None


# ---------- Tatoeba example sentences ----------
examples = {"nb": defaultdict(list), "nn": defaultdict(list)}
eng_file = args.data_dir / "eng_sentences.tsv.bz2"
if eng_file.is_file():
    wanted = {}
    for c, lang in (("nb", "nob"), ("nn", "nno")):
        sent, links = args.data_dir / f"{lang}_sentences.tsv.bz2", args.data_dir / f"{lang}-eng_links.tsv.bz2"
        if not (sent.is_file() and links.is_file()):
            continue
        no = {}
        for line in bz2.open(sent, "rt", encoding="utf-8"):
            sid, _, text = line.rstrip("\n").split("\t", 2)
            if 12 <= len(text) <= 80:
                no[sid] = norm(text)
        for line in bz2.open(links, "rt", encoding="utf-8"):
            a, b = line.split()[:2]
            if a in no:
                wanted.setdefault(b, []).append((c, no[a]))
    english_text = {}
    for line in bz2.open(eng_file, "rt", encoding="utf-8"):
        sid, _, text = line.rstrip("\n").split("\t", 2)
        for tok in re.findall(r"[a-z]+", text.casefold()):
            english_freq[tok] = english_freq.get(tok, 0) + 1
        if sid in wanted:
            english_text[sid] = text.strip()
    seen = set()
    for sid, pairs in wanted.items():
        for c, text in pairs:
            if (c, text) in seen or sid not in english_text or len(english_text[sid]) > 90:
                continue
            seen.add((c, text))
            for tok in {t.strip(".,!?;:«»\"'()").casefold() for t in text.split()}:
                if tok:
                    examples[c][tok].append((text, english_text[sid]))
    for c in examples:
        for tok in examples[c]:
            examples[c][tok].sort(key=lambda e: (len(e[0]), e))
    print("tatoeba examples", {c: len(v) for c, v in examples.items()}, flush=True)


# ---------- corpus frequencies (compounds, genitives, homograph order) ----------
corpus = {}
corpus_file = args.data_dir / "1gram_nob.zip"
if corpus_file.is_file():
    with zipfile.ZipFile(corpus_file) as z, z.open(z.namelist()[0]) as ff:
        for raw in ff:
            parts = raw.decode("latin-1").split()
            if len(parts) != 2 or not parts[0].isdigit():
                continue
            freq, word = int(parts[0]), unicodedata.normalize("NFC", parts[1])
            if freq >= 2 and word.isalpha():
                corpus[word] = corpus.get(word, 0) + freq
    capitalised = {w.lower(): f for w, f in corpus.items() if not w.islower()}
    # Skip words mostly written with a capital letter: names such as Englandsbåten.
    corpus = {w: f for w, f in corpus.items() if w.islower() and f >= capitalised.get(w, 0)}
    print("corpus words", len(corpus), flush=True)

# ---------- compounds: sjokoladefabrikantene = sjokolade + fabrikantene ----------
# Linking letters that ordbank actually uses after a given first part (jul+e, arbeid+s).
linkers = defaultdict(set)
for parts in segmentation.values():
    for i, part in enumerate(parts[:-1]):
        nxt = parts[i + 1]
        if nxt in ("s", "e", "-"):
            linkers[part].add(nxt)
        elif part not in ("s", "e", "-"):
            linkers[part].add("")


def compound_tools(c):
    """Modifier strings (with linking letter) and head forms usable in compounds."""
    mods = {}
    for lemma, by_pos in defs[c].items():
        if len(lemma) < 3 or not lemma.isalpha() or not (set(by_pos) & (CONTENT_POS | {"num", "adv", "prep"})):
            continue
        if not has_english(c, lemma):
            continue
        for link in sorted(linkers.get(lemma, {""})):
            if link != "-":
                mods.setdefault(lemma + link, (lemma, link))
    heads = {}
    for form in sorted(set(defs[c]) | set(lookup[c])):
        if len(form) < 3 or not form.isalpha():
            continue
        for lemma, p in refs(c, form):
            if p in CONTENT_POS and english(c, lemma, p):
                heads.setdefault(form, (lemma, p))
                if p == "noun" and not form.endswith("s"):
                    heads.setdefault(form + "s", (lemma, p))   # genitive counts towards the compound: mannens
                break
    return mods, heads


def split_compound(word, mods, heads):
    """Fewest parts wins; prefer fewer linking letters and a longer head."""
    best = {}

    def solve(i):
        if i in best:
            return best[i]
        options = []
        if word[i:] in heads and len(word) - i >= 3:
            options.append(((1, 0, -(len(word) - i)), [("head", word[i:])]))
        for j in range(i + 3, len(word) - 2):
            piece = word[i:j]
            if piece in mods:
                rest = solve(j)
                if rest:
                    (n, links, head_len), path = rest
                    cost = (n + 1, links + (1 if mods[piece][1] else 0), head_len)
                    options.append((cost, [("mod", piece)] + path))
        best[i] = min(options, default=None)
        return best[i]

    result = solve(0)
    if not result or result[0][0] < 2 or result[0][0] > 4:
        return None
    return [piece for _, piece in result[1]]


def refs(c, w):
    """Dictionary readings of a looked-up string: (lemma, pos) pairs, exact headword first."""
    D = defs[c]
    exact = [(w, p) for p in D.get(w, {})]
    rank = priority.get(w, [])
    forms = sorted(((l, p) for l, p in lookup[c].get(w, ()) if l != w and p in D.get(l, {})),
                   key=lambda lp: (rank.index(lp[0]) if lp[0] in rank else len(rank), lp))
    if rank:
        return [r for r in forms if r[0] in rank] + exact + [r for r in forms if r[0] not in rank]
    # Readings with an English translation first, then the headword itself, then the commoner word.
    return sorted(exact + forms, key=lambda lp: (not english(c, *lp), lp[0] != w, -corpus.get(lp[0], 0), lp))


# Genitives seen in the corpus: dagens, verdens, landets.
for c in ("nb", "nn"):
    for form, readings in list(lookup[c].items()) + [(w, {(w, p) for p in defs[c][w]}) for w in list(defs[c])]:
        gen = form + "s"
        if form.endswith("s") or corpus.get(gen, 0) < args.min_freq or gen in defs[c] or gen in lookup[c]:
            continue
        for lemma, p in sorted(readings):
            if p == "noun" and english(c, lemma, p):
                lookup[c][gen].add((lemma, p))
                base = flabel[c].get((form, lemma, p), "") if form != lemma else "indefinite singular"
                flabel[c].setdefault((gen, lemma, p), (base + " " if base else "") + "genitive")

compounds = {"nb": {}, "nn": {}}   # word -> (parts [(lemma, link)], head form, head lemma, head pos, compound lemma)
for c in ("nb", "nn"):
    if not corpus:
        break
    mods, heads = compound_tools(c)
    known = set(defs[c]) | set(lookup[c])
    forms_of = defaultdict(set)   # (lemma, pos) -> every spelling that leads to it
    for form, readings in lookup[c].items():
        for r in readings:
            if "genitive" not in flabel[c].get((form, *r), ""):   # genitives only where the corpus has them
                forms_of[r].add(form)
    # Split every corpus word, then count each compound over all its forms: sjokoladefabrikant
    # is common enough, so its rare form sjokoladefabrikantene is indexed too.
    found, total = {}, defaultdict(int)
    for word, freq in corpus.items():
        if len(word) < 7:
            continue
        pieces = split_compound(word, mods, heads)
        if pieces:
            head_lemma, head_pos = heads[pieces[-1]]
            stem = word[:len(word) - len(pieces[-1])]
            found[word] = pieces
            total[(stem, head_lemma, head_pos)] += freq
    generated = {}
    for (stem, head_lemma, head_pos), freq in total.items():
        if freq < args.min_freq:
            continue
        mod_pieces = None
        for head_form in sorted(forms_of[(head_lemma, head_pos)] | {head_lemma}):
            word = stem + head_form
            if word in found:
                mod_pieces = found[word][:-1]
                break
        if mod_pieces is None:
            continue
        for head_form in sorted(forms_of[(head_lemma, head_pos)] | {head_lemma}):
            if heads.get(head_form, (None,))[0] == head_lemma and (stem + head_form) not in known:
                generated[stem + head_form] = mod_pieces + [head_form]
    for word, pieces in generated.items():
        head_form = pieces[-1]
        head_lemma, head_pos = heads[head_form]
        stem = word[:len(word) - len(head_form)]
        compound_lemma = stem + head_lemma
        if compound_lemma in defs[c] and head_pos in defs[c][compound_lemma]:
            # A listed compound in an inflected form the sources do not spell out.
            lookup[c][word].add((compound_lemma, head_pos))
            flabel[c].setdefault((word, compound_lemma, head_pos), flabel[c].get((head_form, head_lemma, head_pos), ""))
            continue
        parts = [mods[p] for p in pieces[:-1]] + [(head_lemma, "")]
        compounds[c][word] = (parts, head_form, head_lemma, head_pos, compound_lemma)
    print(c, "compounds", len(compounds[c]), flush=True)


# ---------- rendering ----------
def pos_text(c, lemma, p):
    text = LABELS.get(p, p)
    g = gender[c].get((lemma, p))
    return f"{text}, {g}" if g else text


def compact(c, lemma, p, n=3):
    """celebration, party; feast, festival: glosses without parenthetical notes."""
    out = []
    for gl, _ in english(c, lemma, p):
        gl = re.sub(r" \([^()]*\)", "", gl).strip()
        if gl and gl not in out:
            out.append(gl)
    return "; ".join(out[:n])


def breakdown(c, parts):
    """jul Christmas + natt night + fest party"""
    out = []
    for lemma, _link in parts:
        gl = short_gloss(c, lemma)
        out.append(f"<b>{h(lemma)}</b>" + (f" {h(gl)}" if gl else ""))
    return " + ".join(out)


def lemma_parts(c, lemma):
    parts = [(p, "") for p in segmentation.get(lemma) or [] if p not in ("s", "e", "-")]
    return parts if len(parts) > 1 and all(short_gloss(c, p) for p, _ in parts) else []


def render_lemma(c, w, lemma, p, main, out):
    senses = english(c, lemma, p)
    # The main article (most senses) first: "gå" walk before the rare homograph "gå" notice.
    articles = sorted(OFF[c].get(lemma, {}).get(p, {}).values(), key=len, reverse=True)
    official = [s for sn in articles for s in sn]
    label = flabel[c].get((w, lemma, p), "") if lemma != w else ""
    head = f"<b>{h(lemma)}</b> <i>{h(pos_text(c, lemma, p))}</i>"
    if lemma == w:   # the headword is already printed above: just the part of speech
        head = f"<i>{h(pos_text(c, lemma, p))}</i>"
    else:
        head = f"<i>{h(label) + ' of' if label else 'form of'}</i> " + head
    out.append(f"<div>{head}</div>")
    if senses and not main:   # secondary reading: one compact line
        glosses = compact(c, lemma, p)
        out.append(f"<div>{h(glosses)}</div>")
    elif senses:
        out.append("<div>")
        shown = senses[:5]
        if not any(ex for _, (_, ex) in shown[:3]):
            # No Wiktionary example: a Tatoeba sentence with this form, under the first sense.
            ex = next(iter(examples[c].get(w.casefold(), []) or examples[c].get(lemma.casefold(), [])), None)
            if ex:
                shown = [(shown[0][0], (shown[0][1][0], ex))] + shown[1:]
        for i, (gl, (usage, ex)) in enumerate(shown, 1):
            tag = f"<i>({h(', '.join(usage))})</i> " if usage else ""
            out.append(f"<b>{i}.</b> {tag}{h(gl)}<br/>")
            if ex and i <= 3:
                out.append(f"&#160;&#160;&#160;<i>{h(ex[0])}</i> – {h(ex[1])}<br/>")
        out.append("</div>")
    elif lemma_parts(c, lemma):
        out.append(f"<div>{breakdown(c, lemma_parts(c, lemma))}</div>")
    if official and main:
        small = bool(senses)
        lines = []
        for i, (gl, ex) in enumerate(official[:3 if small else 5], 1):
            lines.append(f"{i}. {h(gl)}" + (f" <i>{h(ex)}</i>" if ex and not small else ""))
        text = "<br/>".join(lines)
        out.append(f"<div><small>{text}</small></div>" if small else f"<div>{text}</div>")
    elif official and not senses:
        out.append(f"<div>{h(official[0][0])}</div>")


def render_entry(w, codes):
    out = []
    found = {c: refs(c, w) for c in codes}
    if len(codes) > 1 and found[codes[0]] and found[codes[1]]:
        first, second = found[codes[0]], found[codes[1]]
        if {l for l, _ in second} <= {l for l, _ in first}:
            codes = codes[:1]   # Nynorsk adds nothing new for this word
        elif (priority.get(w) and first[0][0] not in priority[w] and second[0][0] in priority[w]) or (
                not english(codes[0], *first[0]) and english(codes[1], *second[0])):
            codes = codes[::-1]   # gjekk, kjem: the Nynorsk reading is the one a reader needs
    for n, c in enumerate(codes):
        items = found[c]
        if items and len(codes) > 1 and any(found[k] for k in codes if k != c) and (n or c == "nn"):
            out.append(f"<div><b>{'Nynorsk' if c == 'nn' else 'Bokmål'}</b></div>")
        if items:
            for k, (lemma, p) in enumerate(items[:4]):
                render_lemma(c, w, lemma, p, k == 0 and not n, out)
            if PHRASES[c].get(w):
                lines = [f"<b>{h(e)}</b> {h(ss[0][0])}" for e, ss in list(PHRASES[c][w].items())[:4]]
                out.append("<div><small>" + "<br/>".join(lines) + "</small></div>")
        elif w in compounds[c] and not n:
            parts, head_form, head_lemma, head_pos, compound_lemma = compounds[c][w]
            out.append(f"<div>{breakdown(c, parts)}</div>")
            label = flabel[c].get((head_form, head_lemma, head_pos), "") if head_form != head_lemma else ""
            note = f"compound {LABELS.get(head_pos, head_pos)}" + (f", {label} of {compound_lemma}" if label else "")
            out.append(f"<div><i>{h(note)}</i></div>")
            glosses = compact(c, head_lemma, head_pos)
            if glosses != short_gloss(c, head_lemma):   # more than the breakdown already says
                out.append(f"<div><b>{h(head_lemma)}</b> {h(glosses)}</div>")
    return "".join(out)


header = '''<?xml version="1.0" encoding="UTF-8"?>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:idx="http://www.mobipocket.com/idx" xmlns:mbp="http://www.mobipocket.com"><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8"/><title>Dictionary</title></head><body>'''
SAMPLES = {"skjønte", "gjekk", "husa", "ikkje", "forbehold", "var", "kjem", "festene", "julenattfestene",
           "bøkene", "augneblink", "kjærleik", "tilsynelatende"}


def write(name, lang, codes):
    folder = args.out_dir / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("words*.xhtml"):   # chunks left over from a larger earlier build
        old.unlink()
    title = TITLES[lang]
    keys = set().union(*(set(defs[c]) | set(lookup[c]) | set(compounds[c]) for c in codes))
    chunks, count, report, f = [], 0, {}, None
    for w in sorted(keys, key=lambda x: (x.casefold(), x)):
        # Kindle drops a plain space between two tags ("of</i> <b>bok" shows as "ofbok").
        body = render_entry(w, codes).replace("> <", ">&#160;<")
        if not body:
            continue
        if count % 4500 == 0:
            if f:
                f.write("</mbp:frameset></body></html>")
                f.close()
            filename = f"words{len(chunks)}.xhtml"
            chunks.append(filename)
            f = (folder / filename).open("w", encoding="utf-8")
            f.write(header + "<mbp:frameset>\n")
        f.write(f'<idx:entry name="default" scriptable="yes" spell="yes"><idx:orth value="{h(w)}">'
                f"<b>{h(w)}</b></idx:orth>{body}</idx:entry><mbp:pagebreak/>\n")
        count += 1
        if w in SAMPLES:
            report[w] = body
    f.write("</mbp:frameset></body></html>")
    f.close()
    about = f'''<h1>{h(title)}</h1><p>Look up the form you see in a book: inflected forms point to their dictionary word, and compounds missing from the sources are split into their parts. Made by {AUTHOR}: <a href="https://github.com/niwkvi/norsk-kindle-dictionary">github.com/niwkvi/norsk-kindle-dictionary</a>.</p>
<p>English glosses and examples are adapted from English Wiktionary contributors, extracted by Wiktextract via <a href="https://kaikki.org/">Kaikki.org</a>; <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. For each base word, use its <a href="https://en.wiktionary.org/">Wiktionary</a> page history for contributors. Changes: selection, part-of-speech grouping and reformatting.</p>
<p>Norwegian definitions, examples, expressions and inflections: Bokmålsordboka and Nynorskordboka, Universitetet i Bergen og Språkrådet, <a href="https://ordbokene.no/">ordbøkene.no</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Changes: abridged rendering and search index.</p>
<p>Bokmål morphology and compound splits: Norsk ordbank – Bokmål, National Library of Norway, Språkrådet and University of Bergen, distributed by Språkbanken, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Compound candidates: N-gram – Norwegian Bokmål, Språkbanken, CC0.</p>
<p>Extra example sentences: <a href="https://tatoeba.org/">Tatoeba</a> contributors, <a href="https://creativecommons.org/licenses/by/2.0/fr/">CC BY 2.0 FR</a>.</p>'''
    (folder / "about.xhtml").write_text(header + about + "</body></html>", encoding="utf-8")
    manifest = "".join(f'<item id="d{i}" href="{n}" media-type="application/xhtml+xml"/>' for i, n in enumerate(chunks))
    spine = "".join(f'<itemref idref="d{i}"/>' for i in range(len(chunks)))
    (folder / "dict.opf").write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<package version="2.0" xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{h(title)}</dc:title><dc:creator>{AUTHOR}</dc:creator><dc:language>{lang}</dc:language><dc:identifier id="BookId">norsk-kindle-{lang}</dc:identifier><x-metadata><DictionaryInLanguage>{lang}</DictionaryInLanguage><DictionaryOutLanguage>en</DictionaryOutLanguage><DefaultLookupIndex>default</DefaultLookupIndex></x-metadata></metadata><manifest><item id="about" href="about.xhtml" media-type="application/xhtml+xml"/>{manifest}</manifest><spine><itemref idref="about"/>{spine}</spine><guide><reference type="index" title="Dictionary" href="{chunks[0]}"/><reference type="toc" title="About" href="about.xhtml"/></guide></package>''', encoding="utf-8")
    stats = {"keys": count, "compounds": len(compounds[codes[0]]), "official": OFFSTATS, "sample": report}
    (folder / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(name, count, flush=True)


write("bokmal-nynorsk", "nb", ("nb", "nn"))
write("nynorsk", "nn", ("nn",))
