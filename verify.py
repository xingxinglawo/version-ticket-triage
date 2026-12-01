from pathlib import Path
import csv
from triage import main


def verify():
    directory=Path(__file__).parent / "样例与实测"
    before=(directory/"旧包验收.csv").read_text(encoding="utf-8-sig")
    after=(directory/"恢复后验收.csv").read_text(encoding="utf-8-sig")
    # 名称、版本、描述、分类建议、CSV、预期路由、预期理由、应引用的文档。
    cases=[
        ("缺版本","","导出","","","追问","信息不全",""),
        ("缺现象","1.1.0","","","","追问","信息不全",""),
        ("旧版入口","1.0.0","导出","","","答复","有效条目一致","KB-101"),
        ("新版同义表达","1.1.0","如何下载报表","","","答复","有效条目一致","KB-201"),
        ("有效文档冲突","1.1.0","收不到通知","","","转人工","同版本处置意见冲突","KB-301, KB-302"),
        ("只有撤回文档","1.1.0","导入失败","","","转人工","无适用有效条目",""),
        ("未知版本","9.0.0","导出","","","转人工","无适用有效条目",""),
        ("模拟分类提示","1.1.0","页面卡住了","export","","追问","仅有分类建议",""),
        ("双重意图","1.1.0","导入后要导出","","","追问","多个问题类别",""),
        ("交付错版","1.1.0","导出","",before,"转人工","交付版本不一致",""),
        ("报告补足版本","","导出","",after,"答复","有效条目一致","KB-201"),
        ("口述版本有误","1.0.0","导出","",after,"追问","口述与实测版本不一致",""),
        ("异常格式","1.1.0","导出","","a,b\n1,2","追问","验收文件无有效证据",""),
    ]
    rows=[]
    for name,version,question,hint,raw,route,reason,refs in cases:
        result=main("报表台", version,question,hint,raw)
        assert (result["route"],result["reason"],result["citations"])==(route,reason,refs), name
        if name=="有效文档冲突":
            assert "KB-301 →" in result["handoff"] and "KB-302 →" in result["handoff"]
        if name=="新版同义表达":
            assert "任务中心" in result["reply"] and "KB-202" not in result["citations"]
        if name in ("有效文档冲突","交付错版","报告补足版本"):
            (directory/(name+"-交接单.md")).write_text(result["handoff"]+"\n",encoding="utf-8")
        rows.append([name,route,result["route"],reason,refs,"通过"])
    with (directory/"分诊验收.csv").open("w",encoding="utf-8-sig",newline="") as f:
        out=csv.writer(f);out.writerow(["场景","预期","实测","依据","引用","结果"]);out.writerows(rows)
    print(f"{len(rows)}/{len(cases)} passed")


if __name__=="__main__":
    verify()

