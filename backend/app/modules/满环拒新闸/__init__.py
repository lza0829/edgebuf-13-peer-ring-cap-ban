"""满环拒新闸。

本环满、拒新策下再灌即拒，回包错码固定为「借容护照空」（本环超容灌帧
不持借容护照）。主链 边缓栈.灌一撮帧 落闸，本模块钉死错码供断言。
"""
from __future__ import annotations

from app.modules import 边缓栈

错码 = 边缓栈.错码_借容护照空
