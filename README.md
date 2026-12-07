# Norsk for Kindle

An offline Norwegian dictionary for Kindle. Bokmål first, with a dedicated Nynorsk edition.

Look up the form you see in a book, not just the dictionary form: **bøkene → bok**, **gjekk → gå**. Entries combine English glosses with Norwegian definitions, examples and expressions where available.

## Editions

| Edition | Lookup keys | Use |
| --- | ---: | --- |
| Bokmål + Nynorsk | 662,045 | Bokmål books, with a separate Nynorsk section in matching entries |
| Nynorsk | 428,587 | Books tagged as Nynorsk |

Counts come from the December 2026 build and include inflected forms, not just headwords. Not every entry has an English gloss. Lookup indexes were checked in software; on-device behavior has not been verified.

## Build locally

Requires Python 3.10+ and [Kindling](https://github.com/open-greek/kindling) (tested with 0.45.1). Download the five inputs listed in [Sources](SOURCES.md) into `data/`.

```sh
python3 scripts/build.py
kindling build build/mixed-v2/dict.opf -o build/Bokmal-Nynorsk-Kindle.mobi
kindling build build/nynorsk-v2/dict.opf -o build/Nynorsk-Kindle.mobi
```

Run the small offline test with `python3 -m unittest discover -s tests`. It uses original sample entries and does not require the datasets or compiler.

## Install

Copy the appropriate `.mobi` into `documents/dictionaries` on the Kindle over USB. Open a Norwegian book, press and hold a word, then select the dictionary in the lookup panel. Selection depends on the book's language metadata and Kindle firmware.

[Data sources and attribution](SOURCES.md)
