import upgrade3_conversation_memory as memory


class FakeCollection:
    def __init__(self):
        self.docs = []

    def insert_one(self, doc):
        self.docs.append({**doc, "_id": len(self.docs)})

    def find(self, query, projection):
        rows = [d for d in self.docs if d["donor_id"] == query["donor_id"]]

        class Cursor(list):
            def sort(self, keys):
                return Cursor(sorted(self, key=lambda d: [d[k] for k, _ in keys], reverse=True))

            def limit(self, n):
                return Cursor(self[:n])

        return Cursor(rows)


def test_mongo_keeps_latest_events_oldest_first(monkeypatch):
    monkeypatch.setattr(memory, "_mongo", FakeCollection())
    for i in range(4):
        assert memory.append_event("d1", "whatsapp_sent", f"msg {i}")
    memory.append_event("d2", "sms_sent", "other donor")
    assert [e["content"] for e in memory.get_context("d1", last_n=2)] == ["msg 2", "msg 3"]
