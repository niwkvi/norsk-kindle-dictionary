# Norsk for Kindle

An offline Norwegian–English dictionary for Kindle. Bokmål first, with a dedicated Nynorsk edition.

Look up the word exactly as it appears in the book:

- **bøkene**: *definite plural of* **bok**, book
- **gjekk**: *past tense of* **gå**, walk, go
- **dagens**: *definite singular genitive of* **dag**, day
- **sjokoladefabrikantene**: **sjokolade** chocolate + **fabrikant** manufacturer

Each entry opens with numbered English meanings and examples. A short Norwegian definition and common expressions follow in smaller type.

## Download

| Edition | Name on Kindle | Use |
| --- | --- | --- |
| **[Bokmål + Nynorsk](https://github.com/niwkvi/norsk-kindle-dictionary/releases/latest/download/Bokmal-Nynorsk-Kindle.mobi)** | Norwegian–English by niwkvi | Most books. Nynorsk readings appear in matching entries. |
| [Nynorsk](https://github.com/niwkvi/norsk-kindle-dictionary/releases/latest/download/Nynorsk-Kindle.mobi) | Nynorsk–English by niwkvi | Books tagged as Nynorsk |

## Install

1. Copy the `.mobi` into `documents/dictionaries` over USB. On a Mac with a 2024 Kindle, use Amazon's USB File Manager.
2. Open a Norwegian book, press and hold a word, then tap the dictionary name in the lookup panel and select **Norwegian–English by niwkvi**.

## Coverage

| | Bokmål + Nynorsk | Nynorsk |
| --- | ---: | ---: |
| Searchable forms | 1,193,436 | 836,680 |
| Of which split compounds | 509,732 | 390,241 |

The dictionary finds 99.0% of words in a 1.1-billion-word Bokmål news and web corpus and 99.6% in simple Tatoeba sentences. About 89% of words in running text get a full English translation, and another 2% are compounds shown with their parts translated. The rest are mostly names or words with a Norwegian definition only. Words that are not found are mostly old spellings (*idag*, *efterat*), typos and English words.

A compound gets entries for all its forms when its forms together occur at least 20 times in the corpus. Kindle can only find words in its index, so a compound that is missing from the corpus is not found.

## Build

Requires Python 3.10+ and [Kindling](https://github.com/open-greek/kindling) (tested with 0.45.1).

```sh
scripts/download.sh          # inputs from SOURCES.md into data/; streams 3.4 GB, keeps about 270 MB
python3 scripts/build.py     # about 1.5 minutes
kindling build build/bokmal-nynorsk/dict.opf -o build/Bokmal-Nynorsk-Kindle.mobi
kindling build build/nynorsk/dict.opf -o build/Nynorsk-Kindle.mobi
kindling lookup build/Bokmal-Nynorsk-Kindle.mobi bøkene   # check a word
```

`--min-freq` sets the corpus threshold for compounds and genitives (default 20; lower means more entries and a larger file). The corpus, Tatoeba and translation-table files are optional: without them the build skips compounds, genitives, extra examples and English for words that have no Wiktionary entry of their own.

Run the offline test with `python3 -m unittest discover -s tests`. It uses small sample entries and needs neither the datasets nor Kindling.

## License

The dictionary combines sources under CC BY-SA 4.0, CC BY 4.0, CC BY 2.0 FR and CC0; a redistributed build is CC BY-SA 4.0. See [Sources and attribution](SOURCES.md).

## Author

- Natalya Inichkina
