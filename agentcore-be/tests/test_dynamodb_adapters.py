import unittest

from orchestrator.aws.dynamodb import DynamoCacheTable, DynamoIdempotencyStore, DynamoSessionStore, DynamoUserCacheStore


class FakeDynamoTable:
    def __init__(self):
        self.items = []
        self.updated = []

    def query(self, **kwargs):
        key_value = kwargs["ExpressionAttributeValues"][":cache_key"]
        matches = [item for item in self.items if item["cache_key"] == key_value]
        return {"Items": matches}

    def put_item(self, **kwargs):
        condition = kwargs.get("ConditionExpression")
        item = kwargs["Item"]
        if condition and any(existing.get("search_id") == item.get("search_id") for existing in self.items):
            raise ValueError("conditional check failed")
        self.items.append(item)

    def update_item(self, **kwargs):
        self.updated.append(kwargs)


class DynamoAdaptersTest(unittest.TestCase):
    def test_cache_table_queries_by_cache_key(self) -> None:
        table = FakeDynamoTable()
        table.items.append({"cache_key": "abc", "created_at": 1})
        cache_table = DynamoCacheTable(table)

        self.assertEqual(cache_table.query("abc"), [{"cache_key": "abc", "created_at": 1}])

    def test_idempotency_store_uses_conditional_start(self) -> None:
        store = DynamoIdempotencyStore(FakeDynamoTable())

        first = store.start("s1", ttl_seconds=3600)
        second = store.start("s1", ttl_seconds=3600)

        self.assertTrue(first.started)
        self.assertFalse(second.started)

    def test_session_and_user_cache_write_expected_keys(self) -> None:
        session_table = FakeDynamoTable()
        user_table = FakeDynamoTable()

        DynamoSessionStore(session_table).put(session_id="sess", user_id="u1", stage="Discover", last_message="hi")
        DynamoUserCacheStore(user_table).put_persona("user:u1", "Pet-Friendly", 0.8, ["Discover"])

        self.assertEqual(session_table.items[0]["session_id"], "sess")
        self.assertEqual(user_table.items[0]["user_id"], "user:u1")


if __name__ == "__main__":
    unittest.main()
