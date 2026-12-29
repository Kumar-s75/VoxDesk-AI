import os, tempfile, pathlib
from pytest import fixture

temp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + str(pathlib.Path(temp.name) / "test.db")
for (
    name
) in "ADMIN_TOKEN PUBLIC_URL CRM_URL REDIS_URL MONGO_URL MODE TEST_NUMBERS".split():
    os.environ.pop(name, None)
from fastapi.testclient import TestClient
import main, db


@fixture
def client():
    with TestClient(main.app) as c:
        yield c
