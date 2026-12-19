import io
import json
import pathlib
import tempfile
import unittest

from notes.cli import main
from notes_fixture import make_store


def run(*argv, store):
    out = io.StringIO()
    code = main(list(argv), store=store, out=out)
    return code, out.getvalue()


def write(payload):
    path = pathlib.Path(tempfile.mkdtemp()) / "in.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def note(id, title, created, updated=None, tags=(), archived=False, body=""):
    return {"id": id, "title": title, "body": body, "tags": list(tags),
            "created": created, "updated": updated, "archived": archived}


class ImportTest(unittest.TestCase):
    def test_adds_and_updates(self):
        store = make_store()
        path = write({"version": 1, "count": 2, "notes": [
            note(9, "From laptop", "2026-03-10T08:00:00Z", tags=["Laptop"]),
            note(3, "Grocery list v2", "2026-03-02T08:00:00Z", "2026-03-09T08:00:00Z", ["home"]),
        ]})
        code, text = run("import", path, store=store)
        self.assertEqual(code, 0)
        self.assertEqual(text, "imported: 1 added, 1 updated, 0 unchanged\n")
        by_id = {n.id: n for n in store.load()}
        self.assertEqual(by_id[3].title, "Grocery list v2")
        self.assertEqual(by_id[9].tags, {"laptop"})

    def test_invalid_file_changes_nothing(self):
        store = make_store()
        before = store.path.read_bytes()
        path = write({"version": 2, "count": 0, "notes": []})
        code, text = run("import", path, store=store)
        self.assertEqual(code, 2)
        self.assertTrue(text.startswith("import failed: "))
        self.assertEqual(store.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
