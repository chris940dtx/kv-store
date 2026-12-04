# Simple Key-Value Store

A single-process Python database with a custom linear list index, append-only
logging, expiration, transactions, hashes, lists, counters, and range queries.

Run: `python -u main.py`

Test: `python -m unittest discover -s tests -v`

Lint: `python -m pip install ruff` then `python -m ruff check .`

New log records contain JSON arrays of changes, one batch per line. Original
`SET key value` log lines remain readable. Entries contain a key, value, type,
and optional absolute expiration time. Transactions buffer updates, expose them
locally, and append them as one batch on commit. FLUSHDB logs a logical clear.
Only an incomplete final line is truncated during recovery. There is no
concurrent-writer support, log compaction, or checksum-based corruption detection.
