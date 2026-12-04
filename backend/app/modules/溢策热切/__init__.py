"""溢策热切（借照旁听侧）。

持照点只有缓环仓一处：借照表由 边缓栈 主改。本模块只旁听读照、读溢策，
绝不写照、不改本环已用——借容交付时本环满水位纹丝不动。
"""
from __future__ import annotations

from app.modules import 边缓栈


def 旁听借照(c, 邻环号: str) -> dict:
    """只读旁听：返回邻环当前溢策，不产生任何写入。"""
    策 = c.execute("SELECT * FROM 溢弃策 WHERE 环号=?", (邻环号,)).fetchone()
    return {"邻环号": 邻环号, "策略": 策["策略"] if 策 else "拒新", "旁听": True}


def 旁听借照账(c) -> int:
    """借照表只读数：有效照计数，供情屏/核对旁听，不持照。"""
    return c.execute("SELECT COUNT(*) FROM 借照 WHERE 态='有效'").fetchone()[0]
