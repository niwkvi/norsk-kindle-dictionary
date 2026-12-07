# Sources

Place these files in `data/` before building. Full datasets and compiled dictionaries are not tracked in the repository. Upstream snapshots can change; lookup counts can therefore differ from those in the README.

| Local filename | Input |
| --- | --- |
| `nb.jsonl` | [Kaikki: Norwegian Bokmål](https://kaikki.org/dictionary/Norwegian%20Bokm%C3%A5l/index.html), postprocessed JSONL |
| `nn.jsonl` | [Kaikki: Norwegian Nynorsk](https://kaikki.org/dictionary/Norwegian%20Nynorsk/index.html), postprocessed JSONL |
| `bm-uib.tar.gz` | [Ordbøkene Bokmål articles](https://ord.uib.no/bm/fil/article.tar.gz) |
| `nn-uib.tar.gz` | [Ordbøkene Nynorsk articles](https://ord.uib.no/nn/fil/article.tar.gz) |
| `ordbank.zip` | [Norsk ordbank Bokmål full-form list](https://www.nb.no/sbfil/norsk_ordbank/20260915_norsk_ordbank_nob.zip) |

## Attribution

- **English Wiktionary contributors**, via Kaikki / Wiktextract. English glosses and examples are selected, grouped and reformatted. [Copyright and author attribution](https://en.wiktionary.org/wiki/Wiktionary:Copyrights); [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Authors for each headword are listed in its page history. The December build used the 2026-10-01 dump.
- **Bokmålsordboka and Nynorskordboka, Universitetet i Bergen og Språkrådet**. Definitions, selected examples, expressions and inflections are parsed and reformatted. [Open data terms](https://ordbokene.no/eng/about/open-data); [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Norsk ordbank – Bokmål**, distributed by the National Library of Norway's Språkbanken, 15 September 2026 release. Forms are matched to headwords by part of speech. [Dataset and license](https://data.norge.no/en/datasets/cb7ac132-60a4-39f8-84ee-fd8cac1a1cb0/norsk-ordbank-bokmal-2005).

Keep attribution and applicable upstream terms with any redistributed build. Kindling is a separate build tool and is not bundled.
