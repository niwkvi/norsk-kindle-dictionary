# Sources

Place these files in `data/` before building; `scripts/download.sh` fetches all of them. Full datasets and compiled dictionaries are not tracked in the repository. Upstream snapshots can change; lookup counts can therefore differ from those in the README.

| Local filename | Input | Required |
| --- | --- | --- |
| `nb.jsonl` | [Kaikki: Norwegian Bokmål](https://kaikki.org/dictionary/Norwegian%20Bokm%C3%A5l/index.html), postprocessed JSONL | yes |
| `nn.jsonl` | [Kaikki: Norwegian Nynorsk](https://kaikki.org/dictionary/Norwegian%20Nynorsk/index.html), postprocessed JSONL | yes |
| `bm-uib.tar.gz` | [Ordbøkene Bokmål articles](https://ord.uib.no/bm/fil/article.tar.gz) | yes |
| `nn-uib.tar.gz` | [Ordbøkene Nynorsk articles](https://ord.uib.no/nn/fil/article.tar.gz) | yes |
| `ordbank.zip` | [Norsk ordbank Bokmål full-form list](https://www.nb.no/sbfil/norsk_ordbank/20260915_norsk_ordbank_nob.zip) | yes |
| `1gram_nob.zip` | [N-gram – Norwegian Bokmål, unigram frequencies](https://www.nb.no/sbfil/tekst/1gram_nob_f1_freq.zip) | for compounds |
| `en-no-translations.tsv` | Norwegian rows of the translation tables in [Kaikki: English](https://kaikki.org/dictionary/English/index.html), extracted by `scripts/extract_translations.py` | for English on words without their own entry |
| `nob_sentences.tsv.bz2`, `nob-eng_links.tsv.bz2`, `nno_sentences.tsv.bz2`, `nno-eng_links.tsv.bz2`, `eng_sentences.tsv.bz2` | [Tatoeba per-language exports](https://downloads.tatoeba.org/exports/per_language/) | for extra examples |

## Attribution

- **English Wiktionary contributors**, via Kaikki / Wiktextract. English glosses and examples are selected, grouped and reformatted; "alternative form of" glosses are replaced by the meaning of the word they point to. [Copyright and author attribution](https://en.wiktionary.org/wiki/Wiktionary:Copyrights); [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Authors for each headword are listed in its page history.
  English translation tables are reversed to give English meanings to Norwegian words that have no Wiktionary entry of their own (skummel: scary).
- **Bokmålsordboka and Nynorskordboka, Universitetet i Bergen og Språkrådet**. Definitions, selected examples, expressions and inflections are parsed and reformatted. [Open data terms](https://ordbokene.no/eng/about/open-data); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Norsk ordbank – Bokmål**, distributed by the National Library of Norway's Språkbanken, 15 September 2026 release. Forms are matched to headwords by part of speech; its compound segmentation supplies linking letters such as jul+e+fest. [Dataset and license](https://data.norge.no/en/datasets/cb7ac132-60a4-39f8-84ee-fd8cac1a1cb0/norsk-ordbank-bokmal-2005).
- **N-gram – Norwegian Bokmål**, Språkbanken, CC0. Word frequencies select which unlisted compounds get an entry.
- **Tatoeba contributors**. Example sentences with English translations, used where Wiktionary has none. [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).

Keep attribution and applicable upstream terms with any redistributed build. Kindling is a separate build tool and is not bundled.
