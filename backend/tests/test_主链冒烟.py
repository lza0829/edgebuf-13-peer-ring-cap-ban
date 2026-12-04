from pathlib import Path
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-smoke")


from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _腾空本环(client):
    """新预置本环即满；补传落云整环腾空，才能走普通灌帧路径。"""
    client.post("/api/钉确认水位", json={"到序": 0})
    client.post("/api/开补传窗", json={})
    client.post("/api/冲补一截", json={})


def test_预置本环满与满拒(client):
    r = client.post("/api/清场归零")
    assert r.status_code == 200
    情 = r.json()
    assert 情["本环满徽"] == "满"
    assert 情["环已用"] == 情["环容量"]
    assert 情["邻环已用"] == 0
    # 满环再灌固定红：借容护照空。
    r = client.post("/api/灌一撮帧", json={"条数": 1})
    assert r.status_code == 400
    assert r.json()["detail"] == "借容护照空"


def test_清场与灌帧(client):
    client.post("/api/清场归零")
    _腾空本环(client)
    r = client.post("/api/灌一撮帧", json={"条数": 3})
    assert r.status_code == 200
    body = r.json()
    assert len(body["写入"]) == 3
    assert body["情览"]["在环帧"] == 3


def test_水位补传云落(client):
    client.post("/api/清场归零")
    # 预置 8 帧在环（尾序 8）；只确认到第 6 序，补传窗才有 7..8 段。
    client.post("/api/钉确认水位", json={"到序": 6})
    r = client.post("/api/开补传窗", json={})
    assert r.status_code == 200
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 200
    assert r.json()["落数"] >= 1
    # 落 2 帧腾 2 位，再灌 2 帧（序 9、10），再开一段补传。
    client.post("/api/灌一撮帧", json={"条数": 2})
    r = client.post("/api/开补传窗", json={})
    assert r.status_code == 200
    r = client.post("/api/冲补一截", json={})
    assert r.status_code == 200
    assert r.json()["落数"] >= 1
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "通过"


def test_丢旧溢弃(client):
    client.post("/api/清场归零")
    client.post("/api/改溢策", json={"策略": "丢旧"})
    # 容量 8，灌 9 触发丢旧
    r = client.post("/api/灌一撮帧", json={"条数": 9})
    assert r.status_code == 200
    rows = client.get("/api/列表/溢弃账").json()
    assert len(rows) >= 1
