"""Keep the Norwegian rows of English Wiktionary translation tables.

Reads the Kaikki English JSONL on stdin, writes TSV rows to stdout:
code, Norwegian word, English word, part of speech, English sense
"""
import json
import sys

CODES = {"nb": "nb", "nn": "nn", "no": "nb"}   # plain "Norwegian" rows are almost always Bokmål

for line in sys.stdin:
    if '"nb"' not in line and '"nn"' not in line and '"no"' not in line:
        continue
    x = json.loads(line)
    english, pos = x.get("word", ""), x.get("pos", "")
    rows = list(x.get("translations", []))
    for sense in x.get("senses", []):
        rows += sense.get("translations", [])
    for t in rows:
        code = CODES.get(t.get("lang_code") or t.get("code"))
        word = (t.get("word") or "").strip()
        if code and word and "\t" not in word and "\n" not in word:
            sense = " ".join((t.get("sense") or "").split())
            print(code, word, english, pos, sense, sep="\t")
