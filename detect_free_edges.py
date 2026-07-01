# -*- coding: utf-8 -*-
"""
Phase 1: 几何检查模块 (detect_free_edges.py)
=============================================
运行全部 7 项 ANSA Geometry Checks，与 GUI 面板一致。

检查项:
  SingleCons     - 红色自由边 (缝隙/未连接)
  CollapsedCons  - 塌陷边 (退化)
  Cracks         - 裂纹
  NeedleFaces    - 针状面
  OverlapFaces   - 重叠面
  TripleCons     - 蓝色三边汇聚
  UncheckedFaces - 未检查面

运行: Ctrl+Shift+B (VSCode)
  或: run_ansa.bat -b -i ..\DPW4_wb_no_tail_v03.igs ^
                   -execpy "load_script: 'detect_free_edges.py'"
输出: test_results/free_edge_report.txt (文本报告)
      test_results/free_edge_report.json (结构化数据)
"""

import sys, os, json, time
from datetime import datetime

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "test_results")
REPORT_FILE = os.path.join(OUTPUT_DIR, "free_edge_report.txt")
JSON_FILE = os.path.join(OUTPUT_DIR, "free_edge_report.json")

CONS_FIELDS = ['ID', 'Length', 'Start Point', 'End Point']


def run_check(check_name):
    """运行指定的 geometry check"""
    try:
        check_cls = getattr(ansa.base.checks.geometry, check_name)
    except AttributeError:
        return [], f"无此检查"

    try:
        check = check_cls()
    except Exception as e:
        return [], str(e)

    try:
        reports = check.execute(
            check.EXEC_ON_ALL,
            check.CLEAR_OLD,
            check.REPORT_ALWAYS
        )
    except Exception as e:
        return [], str(e)

    entities = []
    status = "ok"
    if reports:
        for report in reports:
            if report.status == "error":
                status = "error"
            for issue in report.issues:
                if issue.entities:
                    entities.extend(issue.entities)
    return entities, status


def main():
    start = time.time()

    print(f"{'='*60}")
    print("  ANSA Geometry Checks")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    # ─── 基本信息 ───
    faces = ansa.base.CollectEntities(0, None, "FACE")
    cons_all = ansa.base.CollectEntities(0, None, "CONS")
    print(f"\n  面 (FACE): {len(faces)}, 边 (CONS): {len(cons_all)}")

    # ─── Geometry 类检查 ───
    check_names = [x for x in dir(ansa.base.checks.geometry) if not x.startswith('_')]
    # FromDescription 需要参数，unmeshedMacros 不是 Check
    skip = {'FromDescription', 'unmeshedMacros'}

    results = {}
    for name in check_names:
        if name in skip:
            continue
        entities, status = run_check(name)
        results[name] = {"count": len(entities), "status": status, "entities": entities}

        if len(entities) > 0:
            bar = " █" * min(len(entities), 8)
            print(f"  ❌ {name:20} : {len(entities):>4} 条{bar}")
        else:
            print(f"  ✅ {name:20} : 0 条")

    # ─── 红色自由边详情 ───
    red = results.get('SingleCons', {})
    if red.get('entities'):
        print(f"\n{'='*60}")
        print("  红色自由边 (SingleCons) 详情")
        print(f"{'='*60}")
        for ent in red['entities']:
            try:
                vals = ent.get_entity_values(1, CONS_FIELDS)
                eid = vals.get('ID', '?')
                length = vals.get('Length', 0)
                sp = vals.get('Start Point', '')
                print(f"  ID={eid:<6} Length={float(length):>10.4f}  Start={sp}")
            except Exception as e:
                print(f"  ID=??  读取失败: {e}")

    # ─── 汇总 ───
    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print("  汇总")
    print(f"{'='*60}")
    has_issues = [(n, r) for n, r in results.items() if r['count'] > 0]
    if has_issues:
        for name, r in has_issues:
            print(f"  ❌ {name:20} : {r['count']} 条")
    else:
        print("  ✅ 全部通过，无问题")
    print(f"\n  耗时: {elapsed:.2f} 秒")
    print(f"{'='*60}")

    # ─── 报告 ───
    total = sum(r['count'] for r in results.values())
    lines = [
        "=" * 60,
        "  ANSA Geometry Checks 报告",
        f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"  耗时: {elapsed:.2f} 秒",
        "=" * 60,
        "",
    ]
    for name, r in results.items():
        icon = "❌" if r['count'] > 0 else "✅"
        lines.append(f"  {icon} {name:20} : {r['count']:>4} 条")
    lines += ["", "-" * 40, f"  总计: {total} 条问题", "=" * 60]

    report = "\n".join(lines)
    print("\n" + report)

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n  报告: {REPORT_FILE}")

    json_data = {
        "检测时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "模型": {"FACE": len(faces), "CONS": len(cons_all)},
        "检查结果": {n: {"数量": r["count"], "状态": r["status"]} for n, r in results.items()},
    }
    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    print(f"  JSON: {JSON_FILE}")
    print(f"\n完成! {time.time()-start:.2f} 秒")


if __name__ == "__main__":
    import ansa
    from ansa import base
    main()
