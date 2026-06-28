from sqlalchemy.exc import IntegrityError
from social_pulse_ai.warehouse import dimension_loader


class DummyKeyColumn:
    key = "name"

    def in_(self, values):
        return values


class DummyModel:
    __name__ = "DummyModel"
    name = DummyKeyColumn()

    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


class DummyObj:
    def __init__(self, name, pk):
        self.name = name
        self.pk = pk


class MockSession:
    def __init__(self):
        self.added = []
        self.flushed = False
        self.rolled_back = False
        self.query_called = False

    def add_all(self, objs):
        self.added.extend(objs)

    def flush(self):
        if not self.flushed:
            self.flushed = True
            raise IntegrityError("duplicate", params=None, orig=None)
        # second flush does nothing

    def rollback(self):
        self.rolled_back = True

    def query(self, model):
        self.query_called = True
        return self

    def filter(self, _):
        return self

    def all(self):
        if self.rolled_back:
            return [DummyObj("a", 1), DummyObj("b", 2)]
        return []


def test_upsert_dimension_integrity_error(monkeypatch):
    # Patch inspect to provide a fake primary key name
    class FakePK:
        name = "pk"

    class FakeInspect:
        primary_key = [FakePK]

    monkeypatch.setattr(dimension_loader, "inspect", lambda model: FakeInspect())

    session = MockSession()
    result = dimension_loader._upsert_dimension(
        session, DummyModel, DummyModel.name, ["a", "b"]
    )
    assert result == {"a": 1, "b": 2}
    assert session.rolled_back is True
    assert len(session.added) == 2
