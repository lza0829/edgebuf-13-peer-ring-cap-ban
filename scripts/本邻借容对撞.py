#!/usr/bin/env python3
"""本邻借容对撞：本环满、邻环空预置下，本环灌与邻环借容交错对撞。

对撞败方不得抬本环已用；样张串联「本环|邻环|护照」可回翻。
独立数据目录，可直接 `python -I scripts/本邻借容对撞.py`。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(ROOT))
os.environ.setdefault("数据目录", str(ROOT / "data-collision"))

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.modules.边缓栈 import 错码_借容护照空  # noqa: E402

错码 = 错码_借容护照空
样张: list[str] = []
红数 = 0
绿数 = 0


def 记(环: dict, 护照: str, 结果: str) -> None:
    样张.append(f"本环已用={环['环已用']}|邻环已用={环['邻环已用']}|护照={护照 or '空'} => {结果}")


def 红(client, path: str, body: dict, 护照: str, 因: str) -> None:
    global 红数
    r = client.post(path, json=body)
    assert r.status_code == 400, f"{因} 应红却绿: {r.status_code} {r.text}"
    assert r.json()["detail"] == 错码 or r.json()["detail"] == 因, r.text
    红数 += 1
    记(client.get("/api/情览").json(), 护照, f"红({因})")


def 绿(client, path: str, body: dict, 护照: str, 签: str) -> dict:
    global 绿数
    r = client.post(path, json=body)
    assert r.status_code == 200, f"{签} 应绿却红: {r.status_code} {r.text}"
    绿数 += 1
    记(client.get("/api/情览").json(), 护照, f"绿({签})")
    return r.json()


def main() -> int:
    with TestClient(app) as client:
        client.post("/api/清场归零")
        起 = client.get("/api/情览").json()
        满水位 = 起["环容量"]
        assert 起["环已用"] == 满水位 and 起["邻环已用"] == 0, "预置须为本环满、邻环空"

        # 1. 无照先撞借容入口——红。
        红(client, "/api/借容灌帧", {"护照号": ""}, "", 错码)

        # 2. 无照撞本环灌入口——红，固定错码。
        红(client, "/api/灌一撮帧", {"条数": 1}, "", 错码)

        # 3. 发照后借容绿，落邻环；本环已用不抬。
        照 = 绿(client, "/api/发借照", {}, "", "发借照")
        护照 = 照["护照号"]
        assert 护照.startswith("借照")
        绿(client, "/api/借容灌帧", {"护照号": 护照, "条数": 2}, 护照, "借容2帧")
        情 = client.get("/api/情览").json()
        assert 情["环已用"] == 满水位, "对撞胜方不得抬本环已用"
        assert 情["邻环已用"] == 2

        # 4. 交错再撞：借容后本环灌仍红（本环仍满），败方不抬已用。
        红(client, "/api/灌一撮帧", {"条数": 1}, 护照, 错码)
        情 = client.get("/api/情览").json()
        assert 情["环已用"] == 满水位 and 情["邻环已用"] == 2, "败方不得抬已用"

        # 5. 串环撞：三联对不上即红。
        红(
            client,
            "/api/借容灌帧",
            {"护照号": 护照, "本环号": "环-节甲", "邻环号": "环-节甲"},
            护照,
            "借容护照串环",
        )

        # 6. 抽照后再撞——红。
        client.post("/api/销借照", json={"护照号": 护照})
        红(client, "/api/借容灌帧", {"护照号": 护照}, 护照, "借容护照失效")

        # 7. 半写照撞——红，清残后单独绿，已用停满。
        半 = client.post("/api/写半照", json={}).json()
        红(client, "/api/借容灌帧", {"护照号": 半["护照号"]}, 半["护照号"], "借容护照失效")
        清 = client.post("/api/清半照", json={}).json()
        assert 清["本环已用"] == 满水位, "半截清残后本环已用须停满"
        记(client.get("/api/情览").json(), 半["护照号"], "绿(清残停满)")

        # 8. 缓核对终态全绿。
        k = client.get("/api/缓核对").json()
        assert k["核对位"] == "通过", k
        assert k["本环已用未抬"] is True

    print("== 本邻借容对撞 样张串联（本环|邻环|护照可回翻） ==")
    for i, 行 in enumerate(样张, 1):
        print(f"{i:02d}. {行}")
    print(f"对撞结束：红 {红数} 次，绿 {绿数} 次，终态缓核对通过，本环已用停满水位 {满水位}。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
