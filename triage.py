"""本地 CLI 和 Dify Code 节点共用的工单分诊逻辑。样例知识条目均为虚构。"""
import csv
import io
import re

ALIASES = {"export": ("导出", "下载报表"), "notification": ("通知", "提醒"),
           "import": ("导入", "上传表格")}
ACTIONS = {
    "export-old": "在「报表」页选择「下载 CSV」。",
    "export-new": "在「任务中心 → 导出记录」找到该任务，再下载生成的文件。",
    "notify-user": "在「我的偏好 → 通知」检查订阅。",
    "notify-admin": "请管理员在「团队 → 投递设置」检查通知通道。",
    "import-old": "在「资料 → 批量导入」下载模板。",
}
# 编号、产品、精确版本、问题类别、处置编号、条目状态。
ARTICLES = [
    ("KB-101","报表台","1.0.0","export","export-old","有效"),
    ("KB-201","报表台","1.1.0","export","export-new","有效"),
    ("KB-202","报表台","1.1.0","export","export-old","撤回"),
    ("KB-301","报表台","1.1.0","notification","notify-user","有效"),
    ("KB-302","报表台","1.1.0","notification","notify-admin","有效"),
    ("KB-401","报表台","1.1.0","import","import-old","撤回"),
]


def version_evidence(raw):
    if not raw.strip():
        return None, ""
    try:
        reader = csv.DictReader(io.StringIO(raw.lstrip("\ufeff")), strict=True)
        needed = {"path", "actual_status", "field", "actual_value", "expected_value"}
        if not needed.issubset(reader.fieldnames or []):
            return None, "报告缺少版本验收所需列。"
        rows = [r for r in reader if r.get("path") == "/version"]
        if len(rows) != 1:
            return None, "报告应含唯一一条 /version 检查。"
        row = rows[0]
        actual, expected = row["actual_value"] or "", row["expected_value"] or ""
        if (row["actual_status"] != "200" or row["field"] != "version" or
                not all(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", v) for v in (actual, expected))):
            return None, "报告中的版本响应不可核验。"
        return (actual, expected), ""
    except csv.Error:
        return None, "报告 CSV 格式异常。"


def main(product: str, version: str, symptom: str, topic_hint: str = "",
         acceptance_csv: str = "") -> dict:
    product, version, symptom = (s.strip() for s in (product, version, symptom))
    evidence = []
    citations = []

    def finish(route, reason, reply):
        handoff = "\n".join(["# 技术支持交接单", "", f"产品　{product or '待补'}",
            f"客户填写版本　{version or '待补'}", f"现象　{symptom or '待补'}",
            f"处理结果　{route}", f"判断依据　{reason}", *evidence,
            f"知识条目　{', '.join(citations) or '无'}", f"客户回复　{reply}"])
        return {"route": route, "reason": reason, "reply": reply,
                "citations": ", ".join(citations), "handoff": handoff}

    report, error = version_evidence(acceptance_csv)
    if error:
        return finish("追问", "验收文件无有效证据", error + "请重新导出该环境的验收文件。")
    if report:
        actual, expected = report
        evidence.append(f"验收证据　/version HTTP 200，实测 {actual}，交付要求 {expected}")
        if actual != expected:
            return finish("转人工", "交付版本不一致", "已记录版本差异，请交付同事核实部署包和访问入口。")
        if version and actual != version:
            return finish("追问", "口述与实测版本不一致", "请确认本次打开的环境与报告来源是否相同。")
    effective = report[0] if report else version
    missing = [k for k,v in (("产品名称",product),("运行版本",effective),("具体操作和现象",symptom)) if not v]
    if missing:
        return finish("追问", "信息不全", "请补充" + "、".join(missing) + "。")
    topics = [t for t,words in ALIASES.items() if any(word in symptom for word in words)]
    if len(topics) > 1:
        return finish("追问", "多个问题类别", "请先选一项需要优先处理的操作。")
    if not topics:
        if topic_hint and topic_hint in ALIASES:
            return finish("追问", "仅有分类建议", "请确认问题是否涉及“" + ALIASES[topic_hint][0] + "”，并补充触发步骤。")
        return finish("转人工", "问题类别待确认", "已保留问题描述，请支持同事核实场景。")
    eligible = [a for a in ARTICLES if a[1:4] == (product, effective, topics[0]) and a[5]=="有效"]
    citations.extend(a[0] for a in eligible)
    actions = {a[4] for a in eligible}
    if not actions:
        return finish("转人工", "无适用有效条目", "当前产品和版本缺少可引用的解答，已提交人工复核。")
    if len(actions)>1:
        evidence.extend(f"条目分歧　{a[0]} → {ACTIONS[a[4]]}" for a in eligible)
        return finish("转人工", "同版本处置意见冲突", "两份有效文档对同一问题给出了不同步骤，已请知识库负责人核对。")
    return finish("答复", "有效条目一致", ACTIONS[eligible[0][4]])

