"""一键合成演示数据种子：为本地控制台与简报预览填充完全虚构的情报条目。

- 全部标题、链接与摘要均为合成占位内容，不对应真实公告、价格或发行人。
- 链接统一指向 example.com；分类与重要性复用真实管线的 classify_text。
- 幂等：重复运行按 external_id 去重，不触碰任何非演示数据。
- 不访问网络、不发送任何 webhook。

用法：
    INTEL_DB_PATH=data/demo.db INTEL_ADMIN_USERNAME=admin INTEL_ADMIN_PASSWORD=<12位以上随机密码> \
        uv run python scripts/seed_demo.py
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from intel_daily.adapters.contract import SourceItem  # noqa: E402
from intel_daily.classify import classify_text  # noqa: E402
from intel_daily.db import connect, init_database  # noqa: E402
from intel_daily.items import ItemRepository  # noqa: E402

NOW = datetime.now(timezone.utc)

# (来源 adapter_type, external_id 后缀, 标题, 摘要, 发布距今天数)
DEMO_ITEMS = [
    ("nea_json", "demo-001",
     "示例省能源局发布新型储能项目建设方案（合成演示）",
     "示例省提出到 2027 年新型储能装机目标，配套容量电价与调用机制。本条为合成演示内容。",
     0),
    ("nea_json", "demo-002",
     "示例电网公司公布配电网改造投资计划（合成演示）",
     "示例电网公司计划年内完成配电网智能化改造招标，涉及示例设备厂商。本条为合成演示内容。",
     1),
    ("cninfo_json", "demo-003",
     "示例能源股份有限公司关于向特定对象发行股票申请获得受理的公告（合成演示）",
     "示例能源股份有限公司向特定对象发行股票申请获交易所受理，募投用于示例产能项目。本条为合成演示内容。",
     0),
    ("cninfo_json", "demo-004",
     "示例材料科技股份有限公司重大资产重组进展公告（合成演示）",
     "示例材料科技股份有限公司披露重大资产重组进展，标的审计评估工作推进中。本条为合成演示内容。",
     1),
    ("shfe_dat", "demo-005",
     "示例期货交易所锡主力合约结算价异动提示（合成演示）",
     "示例合约结算价波动超过阈值，提示关注下游成本变化。数值为合成占位，不代表真实行情。",
     0),
    ("gfex_json", "demo-006",
     "示例期货交易所碳酸锂合约持仓结构变化（合成演示）",
     "示例合约前二十席位持仓结构变化，产业客户占比上升。数值为合成占位，不代表真实行情。",
     2),
    ("cpca_html", "demo-007",
     "示例汽车行业协会发布月度乘用车市场展望（合成演示）",
     "示例协会预计本月乘用车零售环比回升，新能源渗透率维持高位。本条为合成演示内容。",
     1),
    ("caam_html", "demo-008",
     "示例汽车工业协会发布产业链运行数据（合成演示）",
     "示例协会公布产量与出口统计口径调整说明。数值为合成占位，不代表真实统计。",
     2),
]


def main() -> int:
    db_path = os.environ.get("INTEL_DB_PATH")
    if not db_path:
        print("FAIL: 需要先设置 INTEL_DB_PATH（建议指向独立的演示数据库，如 data/demo.db）")
        return 1
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    init_database(path)

    with connect(path) as conn:
        sources = {
            r["adapter_type"]: r["id"]
            for r in conn.execute(
                "SELECT id, adapter_type FROM sources WHERE adapter_type <> 'pending_html'"
            ).fetchall()
        }

    repo = ItemRepository(path)
    written = 0
    for adapter_type, ext_id, title, summary, days_ago in DEMO_ITEMS:
        source_id = sources.get(adapter_type)
        if source_id is None:
            print(f"WARN: 未找到来源 {adapter_type}，跳过 {ext_id}")
            continue
        published = NOW - timedelta(days=days_ago, hours=3)
        item = SourceItem(
            external_id=ext_id,
            title=title,
            publisher="合成演示来源",
            published_at=published,
            original_url=f"https://example.com/demo/{ext_id}",
            summary=summary,
            keywords=("合成演示",),
            fetched_at=NOW,
        )
        cls = classify_text(title, summary, item.keywords)
        repo.upsert(source_id, item, category=cls.category, importance=cls.importance)
        written += 1

    print(f"OK: {written} 条合成演示情报已写入 {path}")
    print("   全部内容为占位演示，不代表真实公告、行情或统计。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
