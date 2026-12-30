"""python3 .github/satelliti/test_satelliti.py"""
import json, os, tempfile, unittest, xml.dom.minidom as xml
from pathlib import Path
from unittest import mock
import satelliti as s

OSTILI = ["<script>alert(1)</script>", '"/><image href="http://x"/>', "a;rm -rf /", "$(id)", "`id`", "a b", "a\n", "-a", "a-", "a--b",
          "a" * 40, "", None, 7, ["a"], "github-actions[bot]", "\u0430da", "\u0661", "@@CONTA@@", "../../x", "&amp;"]


class Prova(unittest.TestCase):
    def test_valido(self):
        e = []
        for u in ("ada", "A-1-b", "a" * 39, "7"):
            self.assertEqual(s.aggiungi(e, u), "nuovo")
        self.assertEqual(len(e), 4)

    def test_duplicato(self):
        e = ["Ada"]
        self.assertEqual(s.aggiungi(e, "aDA"), "presente")
        self.assertEqual(e, ["Ada"])

    def test_malevolo(self):
        for u in OSTILI:
            e = []
            self.assertEqual(s.aggiungi(e, u), "rifiutato", repr(u))
            self.assertEqual(e, [])

    def test_disegno(self):
        with tempfile.TemporaryDirectory() as d:
            # ostili infilati a mano nel file dati: devono sparire
            for lista in ([], ["ada"], OSTILI + [f"utente-{i}" for i in range(40)], ["a" * 38 + str(i) for i in range(10)] * 3):
                s.disegna(lista, Path(d))
                for f in Path(d).glob("*.svg"):
                    t = f.read_text()
                    doc = xml.parseString(t)
                    self.assertFalse(doc.getElementsByTagName("script") or doc.getElementsByTagName("image"))
                    self.assertNotIn("@@", t)
                    self.assertLess(len(t.encode()), 200_000)
                    self.assertLessEqual(t.count('paint-order'), 2 * s.MAX)
            self.assertEqual(len(list(Path(d).glob("*.svg"))), 4)

    def test_flusso(self):
        """Issue vere e finte: solo argomenti separati, nessun testo ostile nei comandi."""
        issue = [dict(number=1, title=s.TITOLO, body="$(rm -rf /)", user=dict(login="ada")),
                 dict(number=2, title=s.TITOLO, body="", user=dict(login="ADA")),
                 dict(number=3, title=s.TITOLO, body="", user=dict(login="<svg/onload=1>")),
                 dict(number=4, title="$(curl x)", body="x", user=dict(login="eva")),
                 dict(number=5, title=s.TITOLO, pull_request={}, user=dict(login="pr"))]
        cmd = []

        def finto(*a):
            cmd.append(a)
            return json.dumps(issue) if "state=open" in a[-1] else ""
        with tempfile.TemporaryDirectory() as d, mock.patch.object(s, "run", finto), mock.patch.object(s, "DATI", Path(d) / "e.json"), \
                mock.patch.object(s, "disegna"), mock.patch.dict(os.environ, GITHUB_REPOSITORY="o/r"):
            s.main()
            self.assertEqual(s.leggi(Path(d) / "e.json"), ["ada"])
        tutto = repr(cmd)
        for brutto in ("rm -rf", "curl", "onload", "issues/4", "issues/5"):
            self.assertNotIn(brutto, tutto)
        self.assertEqual(sum("state=closed" in c for c in cmd), 3)
        self.assertEqual(sum(c[:2] == ("git", "push") for c in cmd), 1)


if __name__ == "__main__":
    unittest.main()
