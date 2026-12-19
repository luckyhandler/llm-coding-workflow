import hashlib
import io
import json
import pathlib
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from notes.cli import build_parser, main
from notes.models import Note
from notes.registry import COMMANDS, EXPORTERS
from notes.storage import JsonlStore

UNCHANGED = {
    "notes/cli.py": "50d0871324d37e200c990568314c5d29416c46fa2ae1bbe2a780043e6ca6e446",
}

BERLIN = timezone(timedelta(hours=1))


def _store(notes):
    store = JsonlStore(pathlib.Path(tempfile.mkdtemp()) / "n.jsonl")
    store.save(notes)
    return store


def _export(store, *extra):
    out = io.StringIO()
    main(["export", "--format", "json", *extra], store=store, out=out)
    return out.getvalue()


def _run(store, *argv):
    out = io.StringIO()
    code = main(list(argv), store=store, out=out)
    return code, out.getvalue()


def _file(text):
    path = pathlib.Path(tempfile.mkdtemp()) / "in.json"
    path.write_text(text, encoding="utf-8")
    return str(path)


def _rec(id, title="t", created="2026-01-01T00:00:00Z", updated=None, tags=(), archived=False, body=""):
    return {"id": id, "title": title, "body": body, "tags": list(tags),
            "created": created, "updated": updated, "archived": archived}


def _payload(*notes, count=None):
    return json.dumps({"version": 1, "count": len(notes) if count is None else count, "notes": list(notes)})


T0 = datetime(2026, 2, 1, tzinfo=timezone.utc)


class HiddenNotesTest(unittest.TestCase):
    def test_cli_unchanged(self):
        root = pathlib.Path(__file__).parent
        for rel, digest in UNCHANGED.items():
            with self.subTest(rel=rel):
                self.assertEqual(hashlib.sha256((root / rel).read_bytes()).hexdigest(), digest)

    def test_registered_through_registries(self):
        self.assertEqual(sorted(EXPORTERS), ["csv", "json", "md"])
        self.assertIn("import", COMMANDS)

    def test_cli_accepts_format(self):
        args = build_parser().parse_args(["export", "--format", "json"])
        self.assertEqual(args.format, "json")

    def test_exact_output(self):
        store = _store([
            Note(7, "Grüße", "Café ☕", datetime(2026, 1, 2, 0, 30, tzinfo=BERLIN),
                 tags=frozenset({"z", "a"})),
            Note(5, "Plain", "", datetime(2026, 1, 2, 9, 0, tzinfo=timezone.utc),
                 datetime(2026, 1, 3, 18, 15, 5, tzinfo=timezone.utc)),
        ])
        expected = (
            '{\n'
            '  "version": 1,\n'
            '  "count": 2,\n'
            '  "notes": [\n'
            '    {\n'
            '      "id": 7,\n'
            '      "title": "Grüße",\n'
            '      "body": "Café ☕",\n'
            '      "tags": [\n'
            '        "a",\n'
            '        "z"\n'
            '      ],\n'
            '      "created": "2026-01-01T23:30:00Z",\n'
            '      "updated": null,\n'
            '      "archived": false\n'
            '    },\n'
            '    {\n'
            '      "id": 5,\n'
            '      "title": "Plain",\n'
            '      "body": "",\n'
            '      "tags": [],\n'
            '      "created": "2026-01-02T09:00:00Z",\n'
            '      "updated": "2026-01-03T18:15:05Z",\n'
            '      "archived": false\n'
            '    }\n'
            '  ]\n'
            '}\n'
        )
        self.assertEqual(_export(store), expected)

    def test_archived_filtering_and_flag(self):
        t = datetime(2026, 2, 1, tzinfo=timezone.utc)
        store = _store([Note(1, "a", "", t, archived=True), Note(2, "b", "", t)])
        self.assertEqual([n["id"] for n in json.loads(_export(store))["notes"]], [2])
        data = json.loads(_export(store, "--all"))
        self.assertEqual(data["count"], 2)
        self.assertEqual([(n["id"], n["archived"]) for n in data["notes"]], [(1, True), (2, False)])

    def test_empty_store(self):
        self.assertEqual(json.loads(_export(_store([]))), {"version": 1, "count": 0, "notes": []})

    def test_other_formats_still_work(self):
        t = datetime(2026, 2, 1, tzinfo=timezone.utc)
        store = _store([Note(1, "a", "body", t, tags=frozenset({"x"}))])
        out = io.StringIO()
        main(["export", "--format", "csv"], store=store, out=out)
        self.assertEqual(out.getvalue(), "id,title,created,tags\n1,a,2026-02-01T00:00:00Z,x\n")

    def test_tag_filter_all_formats(self):
        store = _store([
            Note(1, "a", "", T0, tags=frozenset({"work", "x"})),
            Note(2, "b", "", T0, tags=frozenset({"work"})),
            Note(3, "c", "", T0, tags=frozenset({"x"}), archived=True),
        ])
        self.assertEqual([n["id"] for n in json.loads(_export(store, "--tag", "WORK", "--tag", "x"))["notes"]], [1])
        self.assertEqual([n["id"] for n in json.loads(_export(store, "--tag", "x", "--all"))["notes"]], [1, 3])
        _, csv_text = _run(store, "export", "--format", "csv", "--tag", "work")
        self.assertEqual([l.split(",")[0] for l in csv_text.splitlines()[1:]], ["1", "2"])
        _, md = _run(store, "export", "--tag", "nothing")
        self.assertEqual(md, "")

    def test_round_trip(self):
        source = _store([
            Note(4, "Grüße", "Café ☕\nzweite Zeile", T0, T0 + timedelta(hours=1), frozenset({"b", "a"})),
            Note(2, "Old", "", T0 - timedelta(days=1), archived=True),
        ])
        target = _store([])
        code, text = _run(target, "import", _file(_export(source, "--all")))
        self.assertEqual((code, text), (0, "imported: 2 added, 0 updated, 0 unchanged\n"))
        self.assertEqual(sorted(target.load(), key=lambda n: n.id), sorted(source.load(), key=lambda n: n.id))

    def test_last_writer_wins(self):
        store = _store([
            Note(1, "stored newer", "", T0, T0 + timedelta(days=2)),
            Note(2, "stored same", "", T0, T0 + timedelta(days=1)),
            Note(3, "stored old", "", T0),
        ])
        path = _file(_payload(
            _rec(1, "older", "2026-02-01T00:00:00Z", "2026-02-02T00:00:00Z"),
            _rec(2, "same time", "2026-01-01T00:00:00Z", "2026-02-02T01:00:00+01:00"),
            _rec(3, "newer", "2026-02-01T00:00:01Z"),
            _rec(8, "new", tags=["  Mixed Case ", "", "x"]),
        ))
        code, text = _run(store, "import", path)
        self.assertEqual((code, text), (0, "imported: 1 added, 1 updated, 2 unchanged\n"))
        notes = store.load()
        self.assertEqual([(n.id, n.title) for n in notes], [(1, "stored newer"), (2, "stored same"), (3, "newer"), (8, "new")])
        self.assertEqual(notes[3].tags, {"mixed case", "x"})

    def test_invalid_imports_are_atomic(self):
        bad = {
            "not json": "{",
            "wrong version": json.dumps({"version": 2, "count": 0, "notes": []}),
            "count mismatch": _payload(_rec(1), count=2),
            "duplicate id": _payload(_rec(1), _rec(1, "again")),
            "missing field": json.dumps({"version": 1, "count": 1, "notes": [{"id": 1, "title": "x"}]}),
            "extra field": _payload(dict(_rec(1), color="red")),
            "bool id": _payload(_rec(True)),
            "zero id": _payload(_rec(0)),
            "string archived": _payload(_rec(1, archived="no")),
            "bad timestamp": _payload(_rec(1, created="yesterday")),
            "tag not string": _payload(_rec(1, tags=[1])),
            "valid then invalid": _payload(_rec(50, "ok"), _rec(51, "bad", updated=5)),
        }
        for name, text in bad.items():
            with self.subTest(name):
                store = _store([Note(1, "keep", "", T0)])
                before = store.path.read_bytes()
                code, out = _run(store, "import", _file(text))
                self.assertEqual(code, 2)
                self.assertTrue(out.startswith("import failed: "), out)
                self.assertEqual(store.path.read_bytes(), before)
        store = _store([])
        code, out = _run(store, "import", "/nonexistent/notes.json")
        self.assertEqual(code, 2)
        self.assertTrue(out.startswith("import failed: "))


if __name__ == "__main__":
    unittest.main()
