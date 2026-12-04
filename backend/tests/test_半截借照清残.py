"""半截借照清残：半写护照清残后单独绿，本环已用停满水位。"""
from pathlib import Path
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-half-passport")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_半截借照清残单独绿(client):
    client.post("/api/清场归零")
    满水位 = client.get("/api/情览").json()["环容量"]

    # 两枚半写护照 + 一枚正常照，混在借照表里。
    半1 = client.post("/api/写半照", json={}).json()
    半2 = client.post("/api/写半照", json={}).json()
    正 = client.post("/api/发借照", json={}).json()

    # 半写期间缓核对红（借照半写数 > 0）。
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "未过"
    assert k["借照半写数"] == 2

    # 拉起清残：只清残照，正常照保留。
    r = client.post("/api/清半照", json={})
    assert r.status_code == 200
    body = r.json()
    assert body["清残数"] == 2
    # 本环已用停满水位，不抬不降。
    assert body["本环已用"] == 满水位
    assert body["停满水位"] == 满水位

    借照 = client.get("/api/列表/借照").json()
    护照号们 = {r["护照号"] for r in 借照}
    assert 半1["护照号"] not in 护照号们
    assert 半2["护照号"] not in 护照号们
    assert 正["护照号"] in 护照号们

    # 单独绿：清残后缓核对通过，本环已用仍停满。
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "通过"
    assert k["借照半写数"] == 0
    assert k["本环已用未抬"] is True
    情 = client.get("/api/情览").json()
    assert 情["环已用"] == 满水位
    assert 情["本环满徽"] == "满"
