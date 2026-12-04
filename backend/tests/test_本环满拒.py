"""本环满拒：本环满水位预置，满拒回包固定错码「借容护照空」。

先验借容无照红，再回头验本环满拒；本环已用不得被邻环空位抬高。
"""
from pathlib import Path
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-cap-ok")

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

错码 = "借容护照空"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_先借容无照红再本环满拒绿(client):
    client.post("/api/清场归零")
    情 = client.get("/api/情览").json()
    assert 情["本环满徽"] == "满"
    assert 情["环已用"] == 情["环容量"]
    assert 情["邻环已用"] == 0

    # 先借容必须红：无护照直接借容，错码固定。
    r = client.post("/api/借容灌帧", json={"护照号": ""})
    assert r.status_code == 400
    assert r.json()["detail"] == 错码

    # 再回头看本环满拒绿：本环再灌一帧被拒，回包错码固定可断言。
    r = client.post("/api/灌一撮帧", json={"条数": 1, "环号": "环-节甲"})
    assert r.status_code == 400
    assert r.json()["detail"] == 错码

    # 压满溢弃的回包同样带固定错码。
    r = client.post("/api/压满溢弃", json={})
    assert r.status_code == 200
    assert r.json()["ok"] is False
    assert r.json()["错码"] == 错码

    # 邻环空位不得抬本环已用：满拒前后本环已用纹丝不动，入帧簿不多行。
    情 = client.get("/api/情览").json()
    assert 情["环已用"] == 情["环容量"]
    assert 情["在环帧"] == 情["环容量"]
    assert 情["邻环已用"] == 0

    # 缓核对：本环号、护照有无、已用、核对点全绿。
    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "通过"
    assert k["本环已用未抬"] is True
    assert k["借照半写数"] == 0


def test_持照借容成功落邻环不抬本环(client):
    client.post("/api/清场归零")
    照 = client.post("/api/发借照", json={}).json()
    assert 照["护照号"].startswith("借照")
    assert 照["本环号"] == "环-节甲"
    assert 照["邻环号"] == "环-节乙"

    r = client.post(
        "/api/借容灌帧",
        json={"护照号": 照["护照号"], "条数": 2},
    )
    assert r.status_code == 200
    body = r.json()
    # 本环超容灌帧成功时目标环必须是本环自身（借照三联的本环号）。
    assert body["目标本环"] == "环-节甲"
    assert body["落环"] == "环-节乙"
    assert len(body["写入"]) == 2
    for 行 in body["写入"]:
        assert 行["护照号"] == 照["护照号"]

    情 = client.get("/api/情览").json()
    # 本环已用停满水位；邻环吃到 2 帧。
    assert 情["环已用"] == 情["环容量"]
    assert 情["邻环已用"] == 2
    # 入帧簿本环行数不变（本环不多行）。
    assert 情["在环帧"] == 情["环容量"]

    k = client.get("/api/缓核对").json()
    assert k["核对位"] == "通过"
    assert k["本环已用未抬"] is True
    assert k["借照通"] is True
