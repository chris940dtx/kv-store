import json
import math
import time
from copy import deepcopy

from storage import append_record, read_records


class Database:
    def __init__(self, path="data.db"):
        self.entries = []
        self.path = path
        self.pending = None
        self.backup = None
        self._replay_log()

    # Each entry is [key, value, kind, expires_at].
    def _set_in_memory(self, key, value, kind="string", expires_at=None):
        new_entry = [key, deepcopy(value), kind, expires_at]
        for entry in self.entries:
            if entry[0] == key:
                entry[:] = new_entry
                return
        self.entries.append(new_entry)

    def _delete_in_memory(self, key):
        for entry in self.entries:
            if entry[0] == key:
                self.entries.remove(entry)
                return 1
        return 0

    def _apply(self, change):
        if change[0] == "PUT":
            self._set_in_memory(*change[1:])
        elif change[0] == "DEL":
            self._delete_in_memory(change[1])
        elif change[0] == "FLUSHDB":
            self.entries.clear()
        else:
            raise ValueError("Unknown log operation")

    def _replay_log(self):
        for record in read_records(self.path):
            if not record.strip():
                continue
            if record.lstrip().startswith("["):
                for change in json.loads(record):
                    self._apply(change)
            else:
                parts = record.split()
                if len(parts) == 3 and parts[0] == "SET":
                    self._set_in_memory(parts[1], parts[2])
                else:
                    raise ValueError("Invalid legacy log record")

    def _write_changes(self, changes):
        if self.pending is None:
            append_record(json.dumps(changes), self.path)
        else:
            self.pending.extend(deepcopy(changes))
        for change in changes:
            self._apply(change)

    def _find(self, key):
        for entry in self.entries:
            if entry[0] == key:
                if entry[3] is not None and entry[3] <= time.time():
                    self.entries.remove(entry)
                    return None
                return entry
        return None

    def _typed_entry(self, key, kind):
        entry = self._find(key)
        if entry is not None and entry[2] != kind:
            raise ValueError("Wrong value type")
        return entry

    def _put(self, key, value, kind="string", expires_at=None):
        self._write_changes([["PUT", key, value, kind, expires_at]])

    def set(self, key, value):
        self._put(key, value)

    def get(self, key):
        entry = self._typed_entry(key, "string")
        return None if entry is None else entry[1]

    def exists(self, key):
        return int(self._find(key) is not None)

    def delete(self, key):
        if not self.exists(key):
            return 0
        self._write_changes([["DEL", key]])
        return 1

    def mset(self, pairs):
        changes = [["PUT", key, value, "string", None] for key, value in pairs]
        self._write_changes(changes)

    def mget(self, keys):
        values = []
        for key in keys:
            entry = self._find(key)
            values.append(entry[1] if entry and entry[2] == "string" else None)
        return values

    def expire(self, key, seconds):
        entry = self._find(key)
        if entry is None:
            return 0
        if seconds <= 0:
            return self.delete(key)
        self._put(key, entry[1], entry[2], time.time() + seconds)
        return 1

    def ttl(self, key):
        entry = self._find(key)
        if entry is None:
            return -2
        if entry[3] is None:
            return -1
        return max(0, math.ceil(entry[3] - time.time()))

    def range_keys(self, start, end):
        keys = []
        for entry in self.entries[:]:
            key = entry[0]
            if self.exists(key) and (not start or key >= start):
                if not end or key <= end:
                    keys.append(key)
        return sorted(keys)

    def begin(self):
        if self.pending is not None:
            raise ValueError("Transaction already active")
        self.backup = deepcopy(self.entries)
        self.pending = []

    def commit(self):
        if self.pending is None:
            raise ValueError("No active transaction")
        if self.pending:
            append_record(json.dumps(self.pending), self.path)
        self.pending = None
        self.backup = None

    def abort(self):
        if self.pending is None:
            raise ValueError("No active transaction")
        self.entries = self.backup
        self.backup = None
        self.pending = None

    def hset(self, key, field, value):
        entry = self._typed_entry(key, "hash")
        fields = [] if entry is None else deepcopy(entry[1])
        expires_at = None if entry is None else entry[3]
        for pair in fields:
            if pair[0] == field:
                pair[1] = value
                self._put(key, fields, "hash", expires_at)
                return 0
        fields.append([field, value])
        self._put(key, fields, "hash", expires_at)
        return 1

    def hget(self, key, field):
        for pair in self.hgetall(key):
            if pair[0] == field:
                return pair[1]
        return None

    def hgetall(self, key):
        entry = self._typed_entry(key, "hash")
        return [] if entry is None else deepcopy(entry[1])

    def _push(self, key, value, left):
        entry = self._typed_entry(key, "list")
        items = [] if entry is None else entry[1][:]
        expires_at = None if entry is None else entry[3]
        if left:
            items.insert(0, value)
        else:
            items.append(value)
        self._put(key, items, "list", expires_at)
        return len(items)

    def lpush(self, key, value):
        return self._push(key, value, True)

    def rpush(self, key, value):
        return self._push(key, value, False)

    def lrange(self, key, start, stop):
        entry = self._typed_entry(key, "list")
        if entry is None:
            return []
        items = entry[1]
        size = len(items)
        if start < 0:
            start = max(0, size + start)
        if stop < 0:
            stop = size + stop
        if stop < 0 or start > stop:
            return []
        return items[start : stop + 1]

    def lpop(self, key):
        entry = self._typed_entry(key, "list")
        if entry is None or not entry[1]:
            return None
        items = entry[1][:]
        value = items.pop(0)
        if items:
            self._put(key, items, "list", entry[3])
        else:
            self.delete(key)
        return value

    def _change_counter(self, key, amount):
        entry = self._typed_entry(key, "string")
        number = 0 if entry is None else int(entry[1])
        number += amount
        expires_at = None if entry is None else entry[3]
        self._put(key, str(number), "string", expires_at)
        return number

    def incr(self, key):
        return self._change_counter(key, 1)

    def decr(self, key):
        return self._change_counter(key, -1)

    def flushdb(self):
        self._write_changes([["FLUSHDB"]])
