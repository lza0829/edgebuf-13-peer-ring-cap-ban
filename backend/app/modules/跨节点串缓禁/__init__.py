"""跨节点串缓禁。

借容只许跨节点：本环与邻环同节点即拒；跨节点粘贴来的料名禁止复用进
借容交付，借容帧在邻环节点上重新起料名（节点号+邻环序+随机料），
不沿用本环帧号/载荷摘要。
"""
from __future__ import annotations

from app.modules import 边缓栈


def 守跨节点(c, 本环号: str, 邻环号: str) -> None:
    本 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (本环号,)).fetchone()
    邻 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (邻环号,)).fetchone()
    if not 本 or not 邻:
        raise 边缓栈.边缓异常("缓环不存在")
    if 本["节点号"] == 邻["节点号"]:
        raise 边缓栈.边缓异常("借容须跨节点")
