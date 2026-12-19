Teach the notes CLI to move notes between machines: a JSON export format, a tag
filter on export, and an `import` command that merges a JSON export back into a
store. All tests in `test_cli.py`, `test_export_json.py` and `test_import.py`
must pass.

1. `notes export --format json` writes one JSON object:

   ```json
   {
     "version": 1,
     "count": 2,
     "notes": [
       {
         "id": 1,
         "title": "...",
         "body": "...",
         "tags": ["a", "b"],
         "created": "2026-03-01T10:00:00Z",
         "updated": null,
         "archived": false
       }
     ]
   }
   ```

   - Same notes, order and archived filtering (`--all`) as the other formats;
     `count` is the number of exported notes.
   - `tags` is sorted. `created`/`updated` use the timestamp format the rest of
     the project already uses; `updated` is `null` when a note was never updated.
   - Pretty-printed with 2-space indentation, keys in the order shown,
     non-ASCII text written as-is (not `\u`-escaped), and a trailing newline.

2. `notes export --tag TAG` keeps only notes that have the tag, for every format.
   `--tag` can be repeated; a note must then have all the given tags. Tags match
   case-insensitively.

3. `notes import FILE` merges a JSON export (as written by step 1) into the store:
   - A note whose `id` is not in the store is added with that id.
   - A note whose `id` is already in the store replaces the stored note only if
     its last change (`updated`, or `created` when `updated` is null) is strictly
     later than the stored note's last change. Otherwise the stored note stays.
   - Stored notes keep their position; added notes are appended in file order.
   - Imported tags are normalised the same way as tags given on the command line.
   - On success it prints `imported: <a> added, <u> updated, <n> unchanged` and
     returns 0.
   - The whole file is validated before anything is written: `version` must be 1,
     `count` must match, every note needs exactly the seven fields above with the
     right JSON types (`id` a positive integer), timestamps must parse, and ids
     must be unique within the file. If the file cannot be read or is invalid it
     prints `import failed: <reason>`, returns 2, and leaves the store untouched.

Follow the way this codebase adds commands and export formats. Do not change
`notes/cli.py` and do not special-case `json` anywhere outside its exporter.

Do not change the tests.
