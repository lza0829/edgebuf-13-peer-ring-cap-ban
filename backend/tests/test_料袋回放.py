"""料袋回放：peer_cap_ok/ 与 peer_cap_borrow/ 两个场景按 JSON 回放。"""
from pathlib import Path
import json
import os
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["数据目录"] = str(ROOT / "data-bags")

from fastapi.testclient import TestClient  # noqa: E402
from app.db import 预置目录  # noqa: E402
from app.main import app  # noqa: E402


def _料袋(名: str) -> dict:
    p = 预置目录 / 名 / "场景.json"
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def client_袋(request):
    袋名 = request.param
    with TestClient(app) as c:
        c.post("/api/清场归零")
        yield c, _料袋(袋名)


@pytest.mark.parametrize("client_袋", ["peer_cap_ok", "peer_cap_borrow"], indirect=True)
def test_料袋回放(client_袋):
    client, 场景 = client_袋
    护照号 = ""
    for 步 in 场景["回放"]:
        if "入口" in 步:
            body = dict(步["body"])
            for k, v in list(body.items()):
                if v == "@护照号":
                    body[k] = 护照号
            r = client.post(步["入口"], json=body)
            assert r.status_code == 步["预期状态"], (场景["场景"], 步, r.text)
            if 步.get("存照"):
                护照号 = r.json()["护照号"]
                assert 护照号.startswith("借照")
            if "预期错码" in 步:
                if r.status_code == 400:
                    assert r.json()["detail"] == 步["预期错码"]
                else:
                    assert r.json()["错码"] == 步["预期错码"]
        else:
            r = client.get(步["核对"])
            assert r.status_code == 200
            for k, v in 步["预期"].items():
                assert r.json()[k] == v, (场景["场景"], k, r.json())
