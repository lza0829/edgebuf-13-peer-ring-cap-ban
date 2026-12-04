"""双环互斥闸。

本环灌与邻环借容是两条互斥路径：
- 本环超容灌帧成功时目标环必须是本环自身，且须核到借容护照三联；
- 借容交付只落邻环，本环已用不得被邻环空位抬高（对撞败方不得抬已用）。
本模块给只读闸口，主链执行。
"""
from __future__ import annotations

from app.modules import 边缓栈


def 本环已用未抬(c) -> bool:
    """本环已用 == 本环在环帧数：任何借容成功后都必须成立。"""
    本 = c.execute(
        "SELECT * FROM 缓环仓 WHERE 环号=?", (边缓栈.本环号,)
    ).fetchone()
    在环 = c.execute(
        "SELECT COUNT(*) FROM 入帧簿 WHERE 环号=? AND 态='在环'",
        (边缓栈.本环号,),
    ).fetchone()[0]
    return bool(本) and 本["已用"] == 在环


def 守(c) -> None:
    if not 本环已用未抬(c):
        raise 边缓栈.边缓异常("双环互斥闸破：本环已用被抬")
