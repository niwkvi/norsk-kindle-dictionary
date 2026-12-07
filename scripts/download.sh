#!/bin/sh
# Download every input listed in SOURCES.md into data/ (about 270 MB).
set -eu
cd "$(dirname "$0")/.."
mkdir -p data
fetch() { [ -s "data/$1" ] || { echo "downloading $1"; curl -fsSL -o "data/$1.part" "$2" && mv "data/$1.part" "data/$1"; }; }

fetch nb.jsonl "https://kaikki.org/dictionary/Norwegian%20Bokm%C3%A5l/kaikki.org-dictionary-NorwegianBokm%C3%A5l.jsonl"
fetch nn.jsonl "https://kaikki.org/dictionary/Norwegian%20Nynorsk/kaikki.org-dictionary-NorwegianNynorsk.jsonl"
fetch bm-uib.tar.gz "https://ord.uib.no/bm/fil/article.tar.gz"
fetch nn-uib.tar.gz "https://ord.uib.no/nn/fil/article.tar.gz"
fetch ordbank.zip "https://www.nb.no/sbfil/norsk_ordbank/20260915_norsk_ordbank_nob.zip"
fetch 1gram_nob.zip "https://www.nb.no/sbfil/tekst/1gram_nob_f1_freq.zip"
for f in nob/nob_sentences nob/nob-eng_links nno/nno_sentences nno/nno-eng_links eng/eng_sentences; do
    fetch "$(basename "$f").tsv.bz2" "https://downloads.tatoeba.org/exports/per_language/$f.tsv.bz2"
done
# English Wiktionary is 3.4 GB: stream it and keep only the Norwegian translation rows.
[ -s data/en-no-translations.tsv ] || { echo "extracting translations from English Wiktionary"
    curl -fsSL "https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl" \
        | python3 -I scripts/extract_translations.py > data/en-no-translations.tsv.part \
        && mv data/en-no-translations.tsv.part data/en-no-translations.tsv; }
echo "all inputs in data/"
