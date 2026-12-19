def unique_entries(entries):
    """Drop rows repeated by overlapping exports, keeping the first occurrence."""
    seen = set()
    result = []
    for entry in entries:
        key = (entry.day, entry.account, entry.amount_cents)
        if key in seen:
            continue
        seen.add(key)
        result.append(entry)
    return result
