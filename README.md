# Norsk for Kindle

An offline Norwegian dictionary for Kindle. Bokmål first, with a dedicated Nynorsk edition.

Look up the form you see in a book, not just the dictionary form: **bøkene → bok**, **gjekk → gå**. Entries combine English glosses with Norwegian definitions, examples and expressions where available.

**[Download for Kindle (.mobi)](https://github.com/niwkvi/norsk-kindle-dictionary/releases/download/v1.0.0/Bokmal-Nynorsk-Kindle.mobi)**

## Editions

| Edition | Searchable forms | Use |
| --- | ---: | --- |
| Bokmål + Nynorsk | 662,045 | Bokmål books, with a separate Nynorsk section in matching entries |
| Nynorsk | 428,587 | Books tagged as Nynorsk |

## Build locally

Requires Python 3.10+ and [Kindling](https://github.com/open-greek/kindling) (tested with 0.45.1). Download the five inputs listed in [Sources](SOURCES.md) into `data/`.

```sh
python3 scripts/build.py
kindling build build/bokmal-nynorsk/dict.opf -o build/Bokmal-Nynorsk-Kindle.mobi
kindling build build/nynorsk/dict.opf -o build/Nynorsk-Kindle.mobi
```

Run the small offline test with `python3 -m unittest discover -s tests`. It uses original sample entries and does not require the datasets or compiler.

## Install

Copy the appropriate `.mobi` into `documents/dictionaries` on the Kindle over USB. Open a Norwegian book, press and hold a word, then select the dictionary in the lookup panel. Not yet tested on a physical Kindle.

[Data sources and attribution](SOURCES.md)
