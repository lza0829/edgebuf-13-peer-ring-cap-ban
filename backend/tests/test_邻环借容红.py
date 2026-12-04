"""邻环借容红：无护照/残照/串环/抽照/同节点/跨节点料名，一律红。"""
from pathlib import Path
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-cap-borrow")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

错码 = "借容护照空"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_无护照借容红(client):
    client.post("/api/清场归零")
    r = client.post("/api/借容灌帧", json={"护照号": ""})
    assert r.status_code == 400
    assert r.json()["detail"] == 错码
    # 凭空捏造护照号同样红。
    r = client.post("/api/借容灌帧", json={"护照号": "借照-不存在"})
    assert r.status_code == 400
    assert r.json()["detail"] == 错码


def test_半写护照禁假绿(client):
    client.post("/api/清场归零")
    半 = client.post("/api/写半照", json={}).json()
    assert 半["态"] == ""
    # 护照半写拉起禁假本环灌绿：残照核不过。
    r = client.post("/api/借容灌帧", json={"护照号": 半["护照号"]})
    assert r.status_code == 400
    # 本环灌帧也不许借半照变绿。
    r2 = client.post("/api/灌一撮帧", json={"条数": 1})
    assert r2.status_code == 400
    assert r2.json()["detail"] == 错码


def test_邻环护照禁串抬本环(client):
    client.post("/api/清场归零")
    照 = client.post("/api/发借照", json={}).json()
    # 串环：拿甲→乙的照去对另一组三联，核照即拒。
    r = client.post(
        "/api/借容灌帧",
        json={
            "护照号": 照["护照号"],
            "本环号": "环-节甲",
            "邻环号": "环-节甲",
        },
    )
    assert r.status_code == 400
    情 = client.get("/api/情览").json()
    # 串抬失败，本环已用不抬。
    assert 情["环已用"] == 情["环容量"]
    assert 情["邻环已用"] == 0


def test_抽护照后再借容须红(client):
    client.post("/api/清场归零")
    照 = client.post("/api/发借照", json={}).json()
    client.post("/api/销借照", json={"护照号": 照["护照号"]})
    r = client.post("/api/借容灌帧", json={"护照号": 照["护照号"]})
    assert r.status_code == 400
    情 = client.get("/api/情览").json()
    assert 情["邻环已用"] == 0
    assert 情["环已用"] == 情["环容量"]


def test_借容须跨节点(client):
    client.post("/api/清场归零")
    # 同节点两环名借容直接红（发照闸与交付闸双拦）。
    r = client.post(
        "/api/发借照",
        json={"本环号": "环-节甲", "邻环号": "环-节甲"},
    )
    assert r.status_code == 400


def test_跨节点料名禁复用(client):
    client.post("/api/清场归零")
    本环帧前 = client.get("/api/列表/入帧簿").json()
    本料名 = {r["帧号"] for r in 本环帧前 if r["环号"] == "环-节甲"}
    照 = client.post("/api/发借照", json={}).json()
    r = client.post(
        "/api/借容灌帧",
        json={"护照号": 照["护照号"], "条数": 2},
    )
    assert r.status_code == 200
    全帧 = client.get("/api/列表/入帧簿").json()
    借帧 = [r for r in 全帧 if r["护照号"] == 照["护照号"]]
    # 跨节点粘贴料名禁止复用进借容交付：新帧号不与本环料名重合。
    assert all(r["帧号"] not in 本料名 for r in 借帧)
    assert all(r["节点号"] == "节乙" for r in 借帧)
    assert all(r["环号"] == "环-节乙" for r in 借帧)


def test_空桩邻环禁借容(client):
    client.post("/api/清场归零")
    照 = client.post("/api/发借照", json={}).json()
    # 把邻环压满后，空桩邻环禁借容。
    r = client.post(
        "/api/借容灌帧",
        json={"护照号": 照["护照号"], "条数": 8},
    )
    assert r.status_code == 200
    情 = client.get("/api/情览").json()
    assert 情["邻环已用"] == 情["邻环容量"]
    r = client.post(
        "/api/借容灌帧",
        json={"护照号": 照["护照号"], "条数": 1},
    )
    assert r.status_code == 400
