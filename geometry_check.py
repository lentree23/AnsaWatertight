# -*- coding: utf-8 -*-
"""
ANSA Geometry Checks
用于 ANSA Script Editor 或 File > Run Python Script 执行。

用法:
    1. 在 ANSA 中打开 .igs/.step 文件
    2. File > Run Python Script > 选择本文件
    3. 结果输出到 Python Console

结果说明:
    SingleCons  = 红色自由边 (有缝隙/未连接)
    CollapsedCons = 塌陷边 (退化)
    Cracks      = 裂纹
    NeedleFaces = 针状面 (细长面)
    OverlapFaces = 重叠面
    TripleCons  = 蓝色三边汇聚 (多余的连接)
    UncheckedFaces = 未检查面
"""

import sys
from datetime import datetime


def geometry_checks():
    """执行所有的 Geometry Checks"""

    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        except Exception:
            pass

    from ansa import base
    from ansa import constants

    out = []

    def log(msg=""):
        out.append(str(msg))

    log("=" * 60)
    log("  ANSA Geometry Checks")
    log("  Time: " + datetime.now().strftime('%H:%M:%S'))
    log("=" * 60)

    # ---- 模型信息 ----
    faces = base.CollectEntities(0, None, "FACE")
    cons_all = base.CollectEntities(0, None, "CONS")
    parts = base.CollectEntities(0, None, "ANSAPART")

    log("")
    log("  FACE : " + str(len(faces)))
    log("  CONS : " + str(len(cons_all)))
    log("  PART : " + str(len(parts)))
    log("  Deck : " + str(base.CurrentDeck()))

    # ---- 运行检查 ----
    all_checks = [x for x in dir(base.checks.geometry) if not x.startswith('_')]
    skip_names = {'FromDescription', 'unmeshedMacros'}

    results = []
    total = 0

    for name in all_checks:
        if name in skip_names:
            continue

        try:
            check_cls = getattr(base.checks.geometry, name)
            check = check_cls()
            reports = check.execute(
                check.EXEC_ON_ALL,
                check.CLEAR_OLD,
                check.REPORT_ALWAYS
            )
        except Exception as e:
            log("  [?] " + name + " -> " + str(e)[:60])
            continue

        entities = []
        status = "ok"
        if reports:
            for report in reports:
                if report.status == "error":
                    status = "error"
                for issue in report.issues:
                    if issue.entities:
                        entities.extend(issue.entities)

        count = len(entities)
        total += count
        results.append((name, count, status, entities))

    # ---- 结果 ----
    log("")
    log("=" * 60)
    log("  Results")
    log("=" * 60)

    for name, count, status, entities in results:
        if count > 0:
            log("  [FAIL] " + name + " : " + str(count))
        else:
            log("  [OK]   " + name + " : 0")

    # ---- 红色自由边详情 ----
    for name, count, status, entities in results:
        if name == "SingleCons" and entities:
            log("")
            log("=" * 60)
            log("  SingleCons (Red Free Edges) Detail")
            log("=" * 60)
            log("  ID    Length      Start Point")
            log("  " + "-" * 50)
            fields = ['ID', 'Length', 'Start Point']
            for ent in entities:
                try:
                    vals = ent.get_entity_values(1, fields)
                    eid = vals.get('ID', '?')
                    length = float(vals.get('Length', 0))
                    sp = str(vals.get('Start Point', ''))
                    log("  {0:>6} {1:>10.4f}  {2}".format(eid, length, sp[:35]))
                except Exception:
                    pass

    # ---- 汇总 ----
    log("")
    log("=" * 60)
    log("  Summary")
    log("=" * 60)
    for name, count, status, entities in results:
        if count > 0:
            log("  [FAIL] " + name + " : " + str(count))
    if total == 0:
        log("  [OK]   All passed")
    log("")
    log("  Total issues: " + str(total))
    log("=" * 60)

    # 统一输出
    print("\n".join(out))

    # 弹出信息 (GUI 模式)
    for fn_name in ['Info', 'Message', 'Warning', 'InfoBox']:
        try:
            fn = getattr(base, fn_name)
            fn("Geometry Checks completed.\nTotal: " + str(total) + " issues")
            break
        except Exception:
            pass

    return results


if __name__ == "__main__":
    geometry_checks()
