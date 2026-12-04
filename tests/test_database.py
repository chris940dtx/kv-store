import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "data.db"
        self.db = Database(self.path)

    def restart(self):
        return Database(self.path)

    def test_set_get_delete(self):
        self.assertIsNone(self.db.get("a"))
        self.db.set("a", "first")
        self.db.set("a", "second")
        log = self.path.read_bytes()
        self.assertEqual(self.restart().get("a"), "second")
        self.assertEqual(self.path.read_bytes(), log)
        self.assertEqual(self.db.exists("a"), 1)
        self.assertEqual(self.db.delete("a"), 1)
        self.assertEqual(self.db.delete("a"), 0)
        self.assertEqual(self.restart().exists("a"), 0)

    def test_multi_range(self):
        self.db.mset([("c", "3"), ("a", "1"), ("b", "2")])
        self.assertEqual(self.db.mget(["b", "a", "z"]), ["2", "1", None])
        self.assertEqual(self.restart().range_keys("", "b"), ["a", "b"])
        self.assertEqual(self.db.range_keys("b", ""), ["b", "c"])

    def test_expiry(self):
        with patch("database.time.time", return_value=100):
            self.db.set("a", "1")
            self.assertEqual(self.db.ttl("a"), -1)
            self.assertEqual(self.db.expire("a", 2), 1)
            self.assertEqual(self.db.ttl("a"), 2)
        with patch("database.time.time", return_value=103):
            self.assertIsNone(self.restart().get("a"))
            self.assertEqual(self.db.ttl("a"), -2)

    def test_transactions(self):
        self.db.set("a", "old")
        self.db.begin()
        self.db.set("a", "new")
        self.assertEqual(self.db.get("a"), "new")
        self.assertEqual(self.restart().get("a"), "old")
        self.db.abort()
        self.assertEqual(self.db.get("a"), "old")
        self.db.begin()
        self.db.set("a", "committed")
        self.db.set("b", "2")
        self.db.commit()
        self.assertEqual(self.restart().mget(["a", "b"]), ["committed", "2"])

    def test_hash_list_counter(self):
        self.assertEqual(self.db.hset("person", "name", "Alex"), 1)
        self.assertEqual(self.db.hset("person", "name", "Sam"), 0)
        self.db.hset("person", "age", "23")
        self.db.lpush("items", "one")
        self.db.rpush("items", "two")
        self.db.lpush("items", "three")
        self.assertEqual(self.db.lrange("items", 0, -1), ["three", "one", "two"])
        self.assertEqual(self.db.lpop("items"), "three")
        self.assertEqual(self.db.incr("counter"), 1)
        self.assertEqual(self.db.incr("counter"), 2)
        self.assertEqual(self.db.decr("counter"), 1)
        recovered = self.restart()
        self.assertEqual(recovered.hget("person", "name"), "Sam")
        self.assertEqual(recovered.hgetall("person"), [["name", "Sam"], ["age", "23"]])
        self.assertEqual(recovered.lrange("items", 0, -1), ["one", "two"])
        self.assertEqual(recovered.get("counter"), "1")
        recovered.flushdb()
        self.assertEqual(self.restart().range_keys("", ""), [])

    def test_legacy_and_incomplete_log(self):
        self.path.write_bytes(b'SET a old\n[["PUT", "broken"')
        recovered = self.restart()
        self.assertEqual(recovered.get("a"), "old")
        recovered.set("a", "new")
        self.assertEqual(self.restart().get("a"), "new")

    def test_cli(self):
        main = Path(__file__).resolve().parents[1] / "main.py"
        result = subprocess.run(
            [sys.executable, "-u", str(main)],
            input='SET a 1\nGET a\nMGET a missing\nRANGE "" ""\nGET missing\n',
            text=True,
            capture_output=True,
            cwd=self.temp.name,
            check=True,
        )
        self.assertEqual(
            result.stdout.splitlines(), ["OK", "1", "1", "nil", "a", "END", ""]
        )


if __name__ == "__main__":
    unittest.main()
