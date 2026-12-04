"""边侧遥测缓冲主链。

借容护照（借照）特性的持照点定在缓环仓：借照表由本模块（缓环仓主）建表、
发放、核销与主改；溢弃策模块只旁听读照，不持照、不写照。
"""
from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

默认容量 = 8
本环号 = "环-节甲"
邻环号 = "环-节乙"
本节点号 = "节甲"
邻节点号 = "节乙"

错码_借容护照空 = "借容护照空"


class 边缓异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"


def 摘要(文本: str) -> str:
    return hashlib.sha256(文本.encode("utf-8")).hexdigest()[:16]


def 初始化(c) -> None:
    c.executescript(
        """
CREATE TABLE IF NOT EXISTS 边节点 (
  节点号 TEXT PRIMARY KEY,
  名 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '在线',
  入册时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 缓环仓 (
  环号 TEXT PRIMARY KEY,
  节点号 TEXT NOT NULL,
  容量 INTEGER NOT NULL,
  已用 INTEGER NOT NULL DEFAULT 0,
  头序 INTEGER NOT NULL DEFAULT 0,
  尾序 INTEGER NOT NULL DEFAULT 0,
  建时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 入帧簿 (
  帧号 TEXT PRIMARY KEY,
  节点号 TEXT NOT NULL,
  环号 TEXT NOT NULL,
  序 INTEGER NOT NULL,
  载荷摘要 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '在环',
  入时 TEXT NOT NULL,
  护照号 TEXT
);
CREATE TABLE IF NOT EXISTS 水位钉 (
  环号 TEXT PRIMARY KEY,
  已确认序 INTEGER NOT NULL DEFAULT 0,
  悬空序 INTEGER NOT NULL DEFAULT 0,
  钉时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 溢弃策 (
  环号 TEXT PRIMARY KEY,
  策略 TEXT NOT NULL DEFAULT '拒新',
  改时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 溢弃账 (
  账号 TEXT PRIMARY KEY,
  环号 TEXT NOT NULL,
  帧号 TEXT NOT NULL,
  因 TEXT NOT NULL,
  记时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 补传轨 (
  窗号 TEXT PRIMARY KEY,
  环号 TEXT NOT NULL,
  起序 INTEGER NOT NULL,
  止序 INTEGER NOT NULL,
  态 TEXT NOT NULL DEFAULT '开',
  开时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 云落册 (
  落号 TEXT PRIMARY KEY,
  帧号 TEXT NOT NULL,
  环号 TEXT NOT NULL,
  序 INTEGER NOT NULL,
  云摘要 TEXT NOT NULL,
  落时 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS 空桩 (
  名 TEXT PRIMARY KEY,
  说明 TEXT NOT NULL DEFAULT '',
  态 TEXT NOT NULL DEFAULT '空'
);
CREATE TABLE IF NOT EXISTS 借照 (
  护照号 TEXT PRIMARY KEY,
  本环号 TEXT NOT NULL,
  邻环号 TEXT NOT NULL,
  态 TEXT NOT NULL DEFAULT '有效',
  发时 TEXT NOT NULL,
  销时 TEXT
);
"""
    )


def 清场归零(c) -> dict:
    初始化(c)
    for t in ("云落册", "补传轨", "溢弃账", "溢弃策", "水位钉", "入帧簿", "借照", "缓环仓", "边节点"):
        c.execute(f"DELETE FROM {t}")
    ts = 现在()
    c.execute(
        "INSERT INTO 边节点(节点号,名,态,入册时) VALUES(?,?,?,?)",
        (本节点号, "边缘柜甲", "在线", ts),
    )
    # 预置：本环满水位、邻环空水位；两节点均在线，借容交付才有落点。
    c.execute(
        "INSERT INTO 边节点(节点号,名,态,入册时) VALUES(?,?,?,?)",
        (邻节点号, "边缘柜乙", "在线", ts),
    )
    c.execute(
        "INSERT INTO 缓环仓(环号,节点号,容量,已用,头序,尾序,建时) VALUES(?,?,?,?,?,?,?)",
        (本环号, 本节点号, 默认容量, 0, 0, 0, ts),
    )
    c.execute(
        "INSERT INTO 缓环仓(环号,节点号,容量,已用,头序,尾序,建时) VALUES(?,?,?,?,?,?,?)",
        (邻环号, 邻节点号, 默认容量, 0, 0, 0, ts),
    )
    for 环号 in (本环号, 邻环号):
        c.execute(
            "INSERT INTO 水位钉(环号,已确认序,悬空序,钉时) VALUES(?,?,?,?)",
            (环号, 0, 0, ts),
        )
        c.execute(
            "INSERT INTO 溢弃策(环号,策略,改时) VALUES(?,?,?)",
            (环号, "拒新", ts),
        )
    # 本环预置真满：默认容量帧全部在环，已用=容量，占用与入帧簿对齐。
    for 序 in range(1, 默认容量 + 1):
        帧号 = 新号("帧")
        载荷 = f"{本节点号}:{序}:{uuid.uuid4().hex[:8]}"
        c.execute(
            "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时,护照号) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (帧号, 本节点号, 本环号, 序, 摘要(载荷), "在环", ts, None),
        )
    c.execute(
        "UPDATE 缓环仓 SET 已用=?, 尾序=? WHERE 环号=?",
        (默认容量, 默认容量, 本环号),
    )
    c.execute(
        "UPDATE 水位钉 SET 悬空序=? WHERE 环号=?",
        (默认容量, 本环号),
    )
    c.commit()
    return 情览(c)


def 情览(c) -> dict:
    环 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (本环号,)).fetchone()
    邻 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (邻环号,)).fetchone()
    水 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (本环号,)).fetchone()
    本环满 = bool(环 and 环["已用"] >= 环["容量"])
    return {
        "节点数": c.execute("SELECT COUNT(*) FROM 边节点").fetchone()[0],
        "在线数": c.execute("SELECT COUNT(*) FROM 边节点 WHERE 态='在线'").fetchone()[0],
        "环已用": 环["已用"] if 环 else 0,
        "环容量": 环["容量"] if 环 else 0,
        "已确认序": 水["已确认序"] if 水 else 0,
        "悬空序": 水["悬空序"] if 水 else 0,
        "在环帧": c.execute(
            "SELECT COUNT(*) FROM 入帧簿 WHERE 态='在环' AND 环号=?", (本环号,)
        ).fetchone()[0],
        "溢弃行": c.execute("SELECT COUNT(*) FROM 溢弃账").fetchone()[0],
        "补传窗": c.execute("SELECT COUNT(*) FROM 补传轨 WHERE 态='开'").fetchone()[0],
        "云落行": c.execute("SELECT COUNT(*) FROM 云落册").fetchone()[0],
        # 借容特性同屏徽记：满水位与借照计数，同源缓环仓/借照表。
        "邻环已用": 邻["已用"] if 邻 else 0,
        "邻环容量": 邻["容量"] if 邻 else 0,
        "本环满徽": "满" if 本环满 else "空",
        "有效借照": c.execute(
            "SELECT COUNT(*) FROM 借照 WHERE 态='有效'"
        ).fetchone()[0],
        "借照总数": c.execute("SELECT COUNT(*) FROM 借照").fetchone()[0],
    }


def _环(c, 环号: str):
    环 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (环号,)).fetchone()
    if not 环:
        raise 边缓异常("缓环不存在")
    return 环


# ---------------------------------------------------------------------------
# 借照（借容护照）——缓环仓持照：建表/发放/核销/半写清理均在本模块。
# ---------------------------------------------------------------------------

def _核照(c, 护照号: str, 目标本环: str, 目标邻环: str):
    """核到借容护照（本环号、邻环号、护照号三联）；无照/残照/串环一律红。"""
    if not 护照号:
        raise 边缓异常(错码_借容护照空)
    照 = c.execute("SELECT * FROM 借照 WHERE 护照号=?", (护照号,)).fetchone()
    if not 照:
        raise 边缓异常(错码_借容护照空)
    if 照["态"] != "有效":
        raise 边缓异常("借容护照失效")
    if 照["本环号"] != 目标本环 or 照["邻环号"] != 目标邻环:
        # 邻环护照禁串抬本环：三联对不上即拒。
        raise 边缓异常("借容护照串环")
    return 照


def 发借照(c, 本环: str = 本环号, 邻环: str = 邻环号) -> dict:
    """借容入口之一：发放借容护照。先借容必须红——无照不得交付借容。"""
    # 规则在邻题模块：跨节点串缓禁、邻环禁借容（懒导入避循环）。
    from app.modules.跨节点串缓禁 import 守跨节点
    from app.modules.邻环禁借容 import 守 as 守邻环

    本 = _环(c, 本环)
    邻 = _环(c, 邻环)
    守跨节点(c, 本环, 邻环)
    节 = c.execute("SELECT * FROM 边节点 WHERE 节点号=?", (邻["节点号"],)).fetchone()
    if not 节 or 节["态"] != "在线":
        raise 边缓异常("邻环节点离线禁借容")
    # 空桩邻环禁借容：邻环无可用容量位即不发照。
    守邻环(c, 邻环)
    护照号 = 新号("借照")
    c.execute(
        "INSERT INTO 借照(护照号,本环号,邻环号,态,发时) VALUES(?,?,?,?,?)",
        (护照号, 本环, 邻环, "有效", 现在()),
    )
    c.commit()
    return {
        "护照号": 护照号,
        "本环号": 本环,
        "邻环号": 邻环,
        "态": "有效",
        "情览": 情览(c),
    }


def 销借照(c, 护照号: str) -> dict:
    """抽护照：核销后再借容须红（照在但态非有效，核照即拒）。"""
    照 = c.execute("SELECT * FROM 借照 WHERE 护照号=?", (护照号,)).fetchone()
    if not 照:
        raise 边缓异常(错码_借容护照空)
    if 照["态"] != "有效":
        raise 边缓异常("借容护照已核销")
    c.execute(
        "UPDATE 借照 SET 态='已销', 销时=? WHERE 护照号=?",
        (现在(), 护照号),
    )
    c.commit()
    return {"护照号": 护照号, "态": "已销", "情览": 情览(c)}


def 写半照(c, 本环: str = 本环号, 邻环: str = 邻环号) -> dict:
    """测试钩子：只把护照号插进借照表、态留空，模拟护照半写（不发完整照）。"""
    _环(c, 本环)
    _环(c, 邻环)
    护照号 = 新号("借照")
    c.execute(
        "INSERT INTO 借照(护照号,本环号,邻环号,态,发时) VALUES(?,?,?,?,?)",
        (护照号, 本环, 邻环, "", 现在()),
    )
    c.commit()
    return {"护照号": 护照号, "态": "", "半写": True}


def 清半照(c) -> dict:
    """拉起清残：清掉半写借照；本环已用停在满水位，清残不抬不降。"""
    本 = _环(c, 本环号)
    满水位 = 本["已用"]
    残 = c.execute("SELECT 护照号 FROM 借照 WHERE 态!='有效' AND 态!='已销'").fetchall()
    for r in 残:
        c.execute("DELETE FROM 借照 WHERE 护照号=?", (r["护照号"],))
    c.commit()
    本 = _环(c, 本环号)
    return {
        "清残数": len(残),
        "本环已用": 本["已用"],
        "停满水位": 满水位,
        "情览": 情览(c),
    }


def 借容灌帧(
    c,
    护照号: str,
    条数: int = 1,
    本环: str = 本环号,
    邻环: str = 邻环号,
) -> dict:
    """借容入口（与本环灌一撮帧拆开）：持有效借照，把帧交付到邻环空位。

    目标环必须是本环自身：借照三联里的本环号必须等于发起借容的本环，
    由 _核照 锁死；帧物理落邻环，本环已用不被邻环空位抬高。
    """
    本 = _环(c, 本环)
    邻 = _环(c, 邻环)
    _核照(c, 护照号, 本环, 邻环)
    from app.modules.跨节点串缓禁 import 守跨节点
    from app.modules.邻环禁借容 import 守 as 守邻环
    from app.modules.溢策热切 import 旁听借照

    守跨节点(c, 本环, 邻环)
    节 = c.execute("SELECT * FROM 边节点 WHERE 节点号=?", (邻["节点号"],)).fetchone()
    if not 节 or 节["态"] != "在线":
        raise 边缓异常("邻环节点离线禁借容")
    写入 = []
    for _ in range(max(1, min(条数, 16))):
        邻 = _环(c, 邻环)
        # 溢弃策旁听：借容路径只听邻环空位、不改本环溢策与已用。
        旁听借照(c, 邻环)
        守邻环(c, 邻环)
        序 = 邻["尾序"] + 1
        帧号 = 新号("帧")
        载荷 = f"{邻['节点号']}:{序}:{uuid.uuid4().hex[:8]}"
        ts = 现在()
        c.execute(
            "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时,护照号) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (帧号, 邻["节点号"], 邻环, 序, 摘要(载荷), "在环", ts, 护照号),
        )
        c.execute(
            "UPDATE 缓环仓 SET 已用=已用+1, 尾序=? WHERE 环号=?",
            (序, 邻环),
        )
        c.execute(
            "INSERT INTO 水位钉(环号,已确认序,悬空序,钉时) VALUES(?,?,?,?) "
            "ON CONFLICT(环号) DO UPDATE SET 悬空序=excluded.悬空序, 钉时=excluded.钉时",
            (邻环, 0, 序, ts),
        )
        写入.append({"帧号": 帧号, "环号": 邻环, "序": 序, "护照号": 护照号})
    # 本环已用不得被邻环空位抬高：全程不写本环已用，互斥闸收口验证。
    from app.modules.双环互斥闸 import 守 as 互斥闸

    互斥闸(c)
    c.commit()
    return {"写入": 写入, "目标本环": 本环, "落环": 邻环, "情览": 情览(c)}


# ---------------------------------------------------------------------------
# 本环灌帧
# ---------------------------------------------------------------------------

def 灌一撮帧(c, 条数: int = 3, 环号: str = 本环号) -> dict:
    环 = _环(c, 环号)
    节 = c.execute("SELECT * FROM 边节点 WHERE 节点号=?", (环["节点号"],)).fetchone()
    if not 节 or 节["态"] != "在线":
        raise 边缓异常("离线拒入帧")
    策 = c.execute("SELECT * FROM 溢弃策 WHERE 环号=?", (环号,)).fetchone()
    策略 = 策["策略"] if 策 else "拒新"
    写入 = []
    for i in range(max(1, min(条数, 16))):
        环 = _环(c, 环号)
        if 环["已用"] >= 环["容量"]:
            if 策略 == "拒新":
                # 本环满拒：借容护照空，回包错码固定可断言。
                raise 边缓异常(错码_借容护照空)
            # 丢旧：丢掉头序最早在环帧
            旧 = c.execute(
                "SELECT * FROM 入帧簿 WHERE 环号=? AND 态='在环' ORDER BY 序 ASC LIMIT 1",
                (环号,),
            ).fetchone()
            if not 旧:
                raise 边缓异常("满环无旧可丢")
            c.execute("UPDATE 入帧簿 SET 态='溢弃' WHERE 帧号=?", (旧["帧号"],))
            账号 = 新号("溢")
            c.execute(
                "INSERT INTO 溢弃账(账号,环号,帧号,因,记时) VALUES(?,?,?,?,?)",
                (账号, 环号, 旧["帧号"], "丢旧腾位", 现在()),
            )
            新头 = 环["头序"] + 1
            c.execute(
                "UPDATE 缓环仓 SET 已用=已用-1, 头序=? WHERE 环号=?",
                (新头, 环号),
            )
            环 = _环(c, 环号)
        序 = 环["尾序"] + 1
        帧号 = 新号("帧")
        载荷 = f"{环['节点号']}:{序}:{uuid.uuid4().hex[:8]}"
        ts = 现在()
        c.execute(
            "INSERT INTO 入帧簿(帧号,节点号,环号,序,载荷摘要,态,入时,护照号) "
            "VALUES(?,?,?,?,?,?,?,?)",
            (帧号, 环["节点号"], 环号, 序, 摘要(载荷), "在环", ts, None),
        )
        c.execute(
            "UPDATE 缓环仓 SET 已用=已用+1, 尾序=? WHERE 环号=?",
            (序, 环号),
        )
        c.execute(
            "UPDATE 水位钉 SET 悬空序=?, 钉时=? WHERE 环号=?",
            (序, ts, 环号),
        )
        写入.append({"帧号": 帧号, "序": 序})
    c.commit()
    return {"写入": 写入, "情览": 情览(c)}


def 钉确认水位(c, 环号: str = 本环号, 到序: int | None = None) -> dict:
    环 = _环(c, 环号)
    水 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (环号,)).fetchone()
    if not 水:
        raise 边缓异常("无水位钉")
    if 到序 is None:
        到序 = 环["尾序"]
    if 到序 < 水["已确认序"]:
        raise 边缓异常("水位不可回退")
    if 到序 > 环["尾序"]:
        raise 边缓异常("确认序超过尾序")
    c.execute(
        "UPDATE 水位钉 SET 已确认序=?, 钉时=? WHERE 环号=?",
        (到序, 现在(), 环号),
    )
    c.commit()
    return {"已确认序": 到序, "情览": 情览(c)}


def 改溢策(c, 策略: str, 环号: str = 本环号) -> dict:
    if 策略 not in ("拒新", "丢旧"):
        raise 边缓异常("未知溢策")
    _环(c, 环号)
    c.execute(
        "INSERT INTO 溢弃策(环号,策略,改时) VALUES(?,?,?) "
        "ON CONFLICT(环号) DO UPDATE SET 策略=excluded.策略, 改时=excluded.改时",
        (环号, 策略, 现在()),
    )
    c.commit()
    return {"策略": 策略, "情览": 情览(c)}


def 压满溢弃(c, 环号: str = 本环号) -> dict:
    环 = _环(c, 环号)
    策 = c.execute("SELECT * FROM 溢弃策 WHERE 环号=?", (环号,)).fetchone()
    策略 = 策["策略"] if 策 else "拒新"
    目标 = 环["容量"] + 1
    还需 = max(0, 目标 - 环["已用"])
    if 还需 == 0:
        还需 = 1
    if 策略 == "拒新" and 环["已用"] >= 环["容量"]:
        # 刻意再灌一条以触发拒
        try:
            return 灌一撮帧(c, 1, 环号)
        except 边缓异常 as e:
            return {"ok": False, "错码": str(e), "情览": 情览(c)}
    return 灌一撮帧(c, 还需, 环号)


def 开补传窗(c, 环号: str = 本环号) -> dict:
    水 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (环号,)).fetchone()
    环 = _环(c, 环号)
    if not 水:
        raise 边缓异常("无水位钉")
    起 = 水["已确认序"] + 1
    止 = 环["尾序"]
    if 起 > 止:
        raise 边缓异常("无可补传段")
    开 = c.execute(
        "SELECT * FROM 补传轨 WHERE 环号=? AND 态='开'", (环号,)
    ).fetchone()
    if 开:
        raise 边缓异常("已有开窗")
    窗号 = 新号("窗")
    c.execute(
        "INSERT INTO 补传轨(窗号,环号,起序,止序,态,开时) VALUES(?,?,?,?,?,?)",
        (窗号, 环号, 起, 止, "开", 现在()),
    )
    c.commit()
    return {"窗号": 窗号, "起序": 起, "止序": 止, "情览": 情览(c)}


def 冲补一截(c, 窗号: str = "", 环号: str = 本环号) -> dict:
    if 窗号:
        窗 = c.execute("SELECT * FROM 补传轨 WHERE 窗号=?", (窗号,)).fetchone()
    else:
        窗 = c.execute(
            "SELECT * FROM 补传轨 WHERE 环号=? AND 态='开' ORDER BY 开时 DESC LIMIT 1",
            (环号,),
        ).fetchone()
    if not 窗:
        raise 边缓异常("无开窗")
    if 窗["态"] != "开":
        raise 边缓异常("窗已收")
    帧们 = c.execute(
        "SELECT * FROM 入帧簿 WHERE 环号=? AND 态='在环' AND 序>=? AND 序<=? ORDER BY 序",
        (窗["环号"], 窗["起序"], 窗["止序"]),
    ).fetchall()
    落 = []
    ts = 现在()
    for f in 帧们:
        已 = c.execute("SELECT 1 FROM 云落册 WHERE 帧号=?", (f["帧号"],)).fetchone()
        if 已:
            continue
        落号 = 新号("落")
        c.execute(
            "INSERT INTO 云落册(落号,帧号,环号,序,云摘要,落时) VALUES(?,?,?,?,?,?)",
            (落号, f["帧号"], f["环号"], f["序"], f["载荷摘要"], ts),
        )
        c.execute("UPDATE 入帧簿 SET 态='已落' WHERE 帧号=?", (f["帧号"],))
        落.append(落号)
    if 落:
        最大 = max(f["序"] for f in 帧们) if 帧们 else 窗["止序"]
        c.execute(
            "UPDATE 水位钉 SET 已确认序=?, 钉时=? WHERE 环号=?",
            (最大, ts, 窗["环号"]),
        )
        # 腾环：已落帧不占已用
        已用 = c.execute(
            "SELECT COUNT(*) FROM 入帧簿 WHERE 环号=? AND 态='在环'",
            (窗["环号"],),
        ).fetchone()[0]
        c.execute("UPDATE 缓环仓 SET 已用=? WHERE 环号=?", (已用, 窗["环号"]))
    c.execute("UPDATE 补传轨 SET 态='收' WHERE 窗号=?", (窗["窗号"],))
    c.commit()
    return {"窗号": 窗["窗号"], "落数": len(落), "情览": 情览(c)}


def 半截清缓(c, 环号: str = 本环号) -> dict:
    """故意半截：清在环帧后不改水位，便于邻题补回滚。底座给出可观测半截态。"""
    环 = _环(c, 环号)
    水前 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (环号,)).fetchone()
    c.execute("UPDATE 入帧簿 SET 态='清残' WHERE 环号=? AND 态='在环'", (环号,))
    c.execute("UPDATE 缓环仓 SET 已用=0 WHERE 环号=?", (环号,))
    # 故意不改水位钉 → 半截
    c.commit()
    return {
        "半截": True,
        "环已用": 0,
        "水位仍确认": 水前["已确认序"] if 水前 else 0,
        "情览": 情览(c),
    }


def 缓核对(c, 环号: str = 本环号) -> dict:
    环 = _环(c, 环号)
    水 = c.execute("SELECT * FROM 水位钉 WHERE 环号=?", (环号,)).fetchone()
    在环 = c.execute(
        "SELECT COUNT(*) FROM 入帧簿 WHERE 环号=? AND 态='在环'", (环号,)
    ).fetchone()[0]
    云落 = c.execute(
        "SELECT COUNT(*) FROM 云落册 WHERE 环号=?", (环号,)
    ).fetchone()[0]
    位通 = 环["已用"] == 在环
    水通 = 水 is not None and 水["已确认序"] <= 环["尾序"]
    云通 = 云落 >= 0
    半截脏 = (
        在环 == 0
        and 水 is not None
        and 水["已确认序"] > 0
        and 环["已用"] == 0
        and c.execute(
            "SELECT COUNT(*) FROM 入帧簿 WHERE 环号=? AND 态='清残'", (环号,)
        ).fetchone()[0]
        > 0
        and c.execute(
            "SELECT COUNT(*) FROM 云落册 WHERE 环号=?", (环号,)
        ).fetchone()[0]
        == 0
    )
    # 借容核对点：护照有无、本环号对不对、已用不被邻环空位抬高。
    借照半写 = c.execute(
        "SELECT COUNT(*) FROM 借照 WHERE 态!='有效' AND 态!='已销'"
    ).fetchone()[0]
    # 全量核借容帧（含落在邻环的）：照须存在、三联对得上、落环即照上邻环。
    # 护照后被抽销不追溯判脏——抽照只拦再借容，已交付帧当时持有效照。
    借帧 = c.execute(
        "SELECT * FROM 入帧簿 WHERE 护照号 IS NOT NULL AND 态='在环'"
    ).fetchall()
    借照通 = True
    for f in 借帧:
        照 = c.execute("SELECT * FROM 借照 WHERE 护照号=?", (f["护照号"],)).fetchone()
        if (
            not 照
            or 照["态"] not in ("有效", "已销")
            or 照["本环号"] != 本环号
            or 照["邻环号"] != f["环号"]
        ):
            借照通 = False
            break
    本 = c.execute("SELECT * FROM 缓环仓 WHERE 环号=?", (本环号,)).fetchone()
    本环在环 = c.execute(
        "SELECT COUNT(*) FROM 入帧簿 WHERE 环号=? AND 态='在环'", (本环号,)
    ).fetchone()[0]
    已用未抬 = 本 is not None and 本["已用"] == 本环在环
    ok = 位通 and 水通 and 云通 and not 半截脏 and 借照通 and 借照半写 == 0 and 已用未抬
    return {
        "核对位": "通过" if ok else "未过",
        "环占用对齐": 位通,
        "水位未越尾": 水通,
        "半截脏": 半截脏,
        "云落行": 云落,
        "借照通": 借照通,
        "借照半写数": 借照半写,
        "本环已用未抬": 已用未抬,
        "情览": 情览(c),
    }


def 列表(c, 表: str) -> list[dict]:
    允许 = {
        "边节点",
        "入帧簿",
        "缓环仓",
        "水位钉",
        "溢弃策",
        "溢弃账",
        "补传轨",
        "云落册",
        "空桩",
        "借照",
    }
    if 表 not in 允许:
        raise 边缓异常("未知表")
    rows = c.execute(f"SELECT * FROM {表}").fetchall()
    return [dict(r) for r in rows]
