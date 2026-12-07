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


class DictionaryBuildTest(unittest.TestCase):
    def test_lookup_form_and_edition_order(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for code, word, form in [("nb", "bok", "bøkene"), ("nn", "gå", "gjekk")]:
                row = {"word": word, "pos": "noun" if code == "nb" else "verb",
                       "senses": [{"glosses": ["book" if code == "nb" else "to walk"]}],
                       "forms": [{"form": form}]}
                (folder / f"{code}.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
                data = b'{"article_id":1,"lemmas":[],"body":{"definitions":[]}}'
                with tarfile.open(folder / f'{"bm" if code == "nb" else "nn"}-uib.tar.gz', "w:gz") as archive:
                    member = tarfile.TarInfo("1.json")
                    member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
            with zipfile.ZipFile(folder / "ordbank.zip", "w") as archive:
                archive.writestr("forms.tsv", "1\tbok\t\tboka\tNOUN\tSing\tBOB\n")
            out = folder / "build"
            subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), "--data-dir", str(folder),
                            "--out-dir", str(out)], check=True, capture_output=True, text=True)
            mixed = (out / "mixed-v2/words0.xhtml").read_text(encoding="utf-8")
            nynorsk = (out / "nynorsk-v2/words0.xhtml").read_text(encoding="utf-8")
            for form in ("bøkene", "boka", "gjekk"):
                self.assertIn(f'<idx:orth value="{form}">', mixed)
            self.assertIn('<idx:orth value="gjekk">', nynorsk)
            self.assertNotIn('<idx:orth value="bøkene">', nynorsk)
            self.assertIn("<DictionaryInLanguage>nn</DictionaryInLanguage>",
                          (out / "nynorsk-v2/dict.opf").read_text(encoding="utf-8"))
