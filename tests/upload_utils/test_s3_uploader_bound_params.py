"""Label and keyword values reach SQLite as bound parameters: a quote in a label/keyword neither breaks the query
nor changes its meaning, and LIKE matching is unchanged."""
import json
import sqlite3
import unittest

from common.data import DataSource
from upload_utils.s3_uploader import S3PartitionedUploader as U


def _db(rows):
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE t (label TEXT, content TEXT)")
    con.executemany("INSERT INTO t VALUES (?, ?)", [(l, json.dumps(c)) for l, c in rows])
    return con


def _count(con, built):
    where, params = built
    return con.execute(f"SELECT COUNT(*) FROM t WHERE {where}", params).fetchone()[0]


class TestBoundParams(unittest.TestCase):
    def test_quote_in_x_label_is_data(self):
        con = _db([("#it's", {"tweet_hashtags": ["#it's"]}), ("#other", {"tweet_hashtags": ["#other"]})])
        self.assertEqual(_count(con, U._build_label_conditions(DataSource.X.value, "#it's")), 1)
        self.assertEqual(_count(con, U._build_label_conditions(DataSource.X.value, "x' OR '1'='1")), 0)

    def test_reddit_label_forms(self):
        con = _db([("r/bitcoin", {}), ("r/ethereum", {})])
        self.assertEqual(_count(con, U._build_label_conditions(DataSource.REDDIT.value, "bitcoin")), 1)
        self.assertEqual(_count(con, U._build_label_conditions(DataSource.REDDIT.value, "r/Bitcoin")), 1)
        self.assertEqual(_count(con, U._build_label_conditions(DataSource.REDDIT.value, "x' OR '1'='1")), 0)

    def test_keyword_like_unchanged_and_quote_safe(self):
        con = _db([(None, {"text": "Bitcoin's halving"}), (None, {"text": "nothing here"})])
        self.assertEqual(_count(con, U._build_keyword_conditions(DataSource.X.value, "bitcoin")), 1)
        self.assertEqual(_count(con, U._build_keyword_conditions(DataSource.X.value, "bitcoin's")), 1)
        self.assertEqual(_count(con, U._build_keyword_conditions(DataSource.X.value, "x' OR '1'='1")), 0)
        rcon = _db([(None, {"body": "", "title": "Ethereum news"})])
        self.assertEqual(_count(rcon, U._build_keyword_conditions(DataSource.REDDIT.value, "ethereum")), 1)


if __name__ == "__main__":
    unittest.main()
