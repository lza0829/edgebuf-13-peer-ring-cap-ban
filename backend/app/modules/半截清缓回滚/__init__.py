"""半截清缓回滚（借照半写清残侧）。

护照半写拉起时禁止假报本环灌绿：残照由 边缓栈.清半照 清掉，
本环已用停在满水位，不抬不降。本模块钉清残不变式。
"""
from __future__ import annotations

from app.modules import 边缓栈


def 残照数(c) -> int:
    return c.execute(
        "SELECT COUNT(*) FROM 借照 WHERE 态!='有效' AND 态!='已销'"
    ).fetchone()[0]
