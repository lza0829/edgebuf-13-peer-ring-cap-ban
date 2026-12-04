"""邻环禁借容。

空桩邻环（无空位）禁借容。规则判定在此给出，主链 边缓栈.发借照/借容灌帧
执行时调用；借容护照缺失时统一回错码「借容护照空」。
"""
from __future__ import annotations

from app.modules import 边缓栈

错码 = 边缓栈.错码_借容护照空


def 邻环可借(c, 邻环号: str) -> bool:
    环 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (邻环号,)).fetchone()
    return bool(环 and 环["已用"] < 环["容量"])


def 守(c, 邻环号: str) -> None:
    if not 邻环可借(c, 邻环号):
        raise 边缓栈.边缓异常("空桩邻环禁借容")
