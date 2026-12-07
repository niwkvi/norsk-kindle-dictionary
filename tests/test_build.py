import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def entry(word, pos, gloss, forms=()):
    return {"word": word, "pos": pos, "senses": [{"glosses": [gloss]}],
            "forms": [{"form": f, "tags": tags} for f, tags in forms]}


class DictionaryBuildTest(unittest.TestCase):
    def test_lookup_forms_compounds_and_titles(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = {
                "nb": [entry("bok", "noun", "a book", [("bøkene", ["definite", "plural"])]),
                       entry("hylle", "noun", "a shelf", [("hyllene", ["definite", "plural"])]),
                       entry("kjærlighet", "noun", "love"),
                       entry("kjærleik", "noun", "synonym of kjærlighet")],
                "nn": [entry("gå", "verb", "to walk", [("gjekk", ["past"])])],
            }
            for code, items in rows.items():
                (folder / f"{code}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in items), encoding="utf-8")
                data = b'{"article_id":1,"lemmas":[],"body":{"definitions":[]}}'
                if code == "nb":   # an official article with no Wiktionary entry
                    data = json.dumps({"article_id": 2, "lemmas": [{"lemma": "skummel", "paradigm_info": [
                        {"tags": ["ADJ"], "to": None, "inflection": [{"word_form": "skummelt", "tags": ["Neuter"]}]}]}],
                        "body": {"definitions": [{"type_": "definition", "elements": [
                            {"type_": "explanation", "content": "dyster, uhyggelig", "items": []}]}]}}).encode()
                with tarfile.open(folder / f'{"bm" if code == "nb" else "nn"}-uib.tar.gz', "w:gz") as archive:
                    member = tarfile.TarInfo("1.json")
                    member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
            with zipfile.ZipFile(folder / "ordbank.zip", "w") as archive:
                archive.writestr("forms.tsv", "1\tbok\t\tboka\tNOUN\tFem Sing Def\tBOB\n")
            with zipfile.ZipFile(folder / "1gram_nob.zip", "w") as archive:
                archive.writestr("1gram.frk", "     40 bokhyllene\n     30 Englandsbok\n      9 englandsbok\n     25 bøkenes\n"
                                 .encode("latin-1"))
            (folder / "en-no-translations.tsv").write_text(
                "nb\tskummel\tscary\tadj\tcausing fear\nnb\tskummel\tsinister\tadj\t\n", encoding="utf-8")
            out = folder / "build"
            subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--data-dir", str(folder),
                            "--out-dir", str(out)], check=True, capture_output=True, text=True)
            mixed = (out / "bokmal-nynorsk/words0.xhtml").read_text(encoding="utf-8")
            nynorsk = (out / "nynorsk/words0.xhtml").read_text(encoding="utf-8")
            for form in ("bøkene", "boka", "gjekk", "bokhyllene"):
                self.assertIn(f'<idx:orth value="{form}">', mixed)
            self.assertIn("<i>definite plural of</i>&#160;<b>bok</b>", mixed)
            self.assertNotIn("> <", mixed.split("<mbp:frameset>")[1])
            self.assertIn("<b>bok</b> book + <b>hylle</b> shelf", mixed)
            self.assertNotIn('value="englandsbok"', mixed)   # mostly capitalised: a name
            self.assertIn("<i>definite plural genitive of</i>&#160;<b>bok</b>", mixed)
            self.assertIn("love (= kjærlighet)", mixed)
            self.assertIn("scary (causing fear)", mixed)   # from English translation tables
            self.assertNotIn("<b>skum</b>", mixed)
            self.assertIn('<idx:orth value="gjekk">', nynorsk)
            self.assertNotIn('<idx:orth value="bøkene">', nynorsk)
            opf = (out / "nynorsk/dict.opf").read_text(encoding="utf-8")
            self.assertIn("<DictionaryInLanguage>nn</DictionaryInLanguage>", opf)
            self.assertIn("<dc:title>Nynorsk–English by niwkvi</dc:title>", opf)
            self.assertIn("<dc:title>Norwegian–English by niwkvi</dc:title>",
                          (out / "bokmal-nynorsk/dict.opf").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
