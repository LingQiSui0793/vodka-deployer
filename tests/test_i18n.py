"""English 界面翻译层测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import i18n


def test_tr_chinese_mode_passthrough():
    i18n.set_language("zh")
    assert i18n.tr("浏览") == "浏览"


def test_tr_english_exact_and_fragments():
    i18n.set_language("en")
    try:
        assert i18n.tr("浏览") == "Browse"
        assert i18n.tr("开始一键部署") == "Start One-Click Deployment"
        assert "Step 1" in i18n.tr("第 1 步完成")
        # 路径与真实中文文件名不被误翻
        out = i18n.tr(r"部署报告：C:\Users\lenovo\Desktop\报告.txt")
        assert r"C:\Users\lenovo\Desktop\报告.txt" in out
        assert "Deployment report" in out
        # 原作者标注
        assert i18n.tr("原作者：joeplenty") == "Original author: joeplenty"
        assert "重生游戏" in i18n.tr("Mod 文档原作者：重生游戏（抖音）")
    finally:
        i18n.set_language("zh")
