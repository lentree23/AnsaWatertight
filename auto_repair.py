# -*- coding: utf-8 -*-
"""
Phase 2: 自动修复执行模块 (auto_repair.py)
============================================
依据《标准过程定义》3.0.1 -> 3.0.4 修复流程:

  2.1 全局 Topo 融合     — base.Topo()
  2.2 条件判断            — 重新检测红色边
  2.3 Paste 逐对缝合      — base.ConsPaste(c1, c2)
  2.4 Orient 法向统一     — base.Orient(faces)
  2.5 SetPID 分 Part      — base.SetEntityPart(entity, part)

运行: run_ansa.bat -b -i ..\DPW4_wb_no_tail_v03.igs ^
                   -execpy "load_script: 'auto_repair.py'"
"""

import sys, os, json, time
from datetime import datetime

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "..", "test_results")


# ─── 检测辅助 ─────────────────────────────────────────────

def get_single_cons_entities():
    """返回当前模型中所有 SingleCons (红色自由边) 的实体列表"""
    check = ansa.base.checks.geometry.SingleCons()
    reports = check.execute(check.EXEC_ON_ALL, check.CLEAR_OLD, check.REPORT_ALWAYS)
    entities = []
    if reports:
        for report in reports:
            for issue in report.issues:
                if issue.entities:
                    entities.extend(issue.entities)
    return entities


def count_cons_colors():
    """统计红/黄/蓝 CONS 数量"""
    return {
        "red": ansa.base.CountRedCons(),
        "yellow": ansa.base.CountYellowCons(),
        "blue": ansa.base.CountBlueCons(),
    }


# ─── [2.1] 全局 Topo 融合 ───────────────────────────────

def step_topo():
    """全局 Topo 融合: 合并公差范围内的边"""
    print(f"\n{'='*60}")
    print("  [2.1] 全局 Topo 融合")
    print(f"{'='*60}")

    before = count_cons_colors()
    print(f"  Topo 前: 红={before['red']}, 黄={before['yellow']}, 蓝={before['blue']}")

    try:
        result = ansa.base.Topo()
        print(f"  Topo() 返回: {result}")
    except Exception as e:
        print(f"  Topo 失败: {e}")
        return False

    after = count_cons_colors()
    print(f"  Topo 后: 红={after['red']}, 黄={after['yellow']}, 蓝={after['blue']}")
    print(f"  减少红色边: {before['red'] - after['red']} 条")

    return True


# ─── [2.2] 条件判断 ─────────────────────────────────────

def step_check():
    """检查 Topo 后剩余红色边，返回实体列表"""
    print(f"\n{'='*60}")
    print("  [2.2] 检查剩余红色边")
    print(f"{'='*60}")

    red_entities = get_single_cons_entities()
    print(f"  剩余红色自由边: {len(red_entities)} 条")

    if red_entities:
        print(f"  实体 ID: {[e.get_entity_values(1, ['ID'])['ID'] for e in red_entities[:10]]}")
        if len(red_entities) > 10:
            print(f"  ... 还有 {len(red_entities)-10} 条")
    else:
        print("  全部消除，无需进一步修复")

    return red_entities


# ─── [2.3] Paste 逐对缝合 ──────────────────────────────

def find_nearest_free_edge(cons, all_red, max_dist=10.0):
    """找到与 cons 距离最近的另一条红色自由边"""
    try:
        vals = cons.get_entity_values(1, ['ID', 'Start Point', 'End Point'])
        sp = str(vals.get('Start Point', ''))
        ep = str(vals.get('End Point', ''))
    except Exception:
        return None

    # 解析起点/终点坐标
    def parse_pt(s):
        try:
            parts = s.strip().split(',')
            return tuple(float(x.strip()) for x in parts[:3])
        except:
            return None

    p1 = parse_pt(sp)
    p2 = parse_pt(ep)
    if not p1 or not p2:
        return None

    # 在所有其他红色边中找端点最近的
    best_dist = max_dist
    best_cons = None
    for other in all_red:
        if other == cons:
            continue
        try:
            ov = other.get_entity_values(1, ['Start Point', 'End Point'])
            osp = parse_pt(str(ov.get('Start Point', '')))
            oep = parse_pt(str(ov.get('End Point', '')))
            if not osp or not oep:
                continue
            # 计算端点间最小距离
            d1 = sum((a-b)**2 for a,b in zip(p1, osp))**0.5
            d2 = sum((a-b)**2 for a,b in zip(p1, oep))**0.5
            d3 = sum((a-b)**2 for a,b in zip(p2, osp))**0.5
            d4 = sum((a-b)**2 for a,b in zip(p2, oep))**0.5
            d = min(d1, d2, d3, d4)
            if d < best_dist:
                best_dist = d
                best_cons = other
        except Exception:
            continue

    return best_cons


def step_paste(red_entities, paste_limit=10.0):
    """逐对缝合相邻的红色自由边"""
    print(f"\n{'='*60}")
    print("  [2.3] Paste 逐对缝合 (最大间距: {:.1f})".format(paste_limit))
    print(f"{'='*60}")

    if not red_entities:
        print("  无红色边，跳过")
        return 0

    pasted = 0
    remaining = list(red_entities)
    used_ids = set()

    for i, cons in enumerate(remaining):
        cid = cons.get_entity_values(1, ['ID'])['ID']
        if cid in used_ids:
            continue

        counterpart = find_nearest_free_edge(cons, remaining, paste_limit)
        if counterpart:
            cid2 = counterpart.get_entity_values(1, ['ID'])['ID']
            if cid2 in used_ids:
                continue

            try:
                result = ansa.base.ConsPaste(cons, counterpart)
                if result:
                    used_ids.add(cid)
                    used_ids.add(cid2)
                    pasted += 1
                    print(f"  Paste OK: CONS {cid} <-> {cid2}")
            except Exception as e:
                print(f"  Paste FAIL: CONS {cid} <-> {cid2}: {e}")

    print(f"  成功缝合: {pasted} 对")
    return pasted


# ─── [2.4] Orient 法向统一 ─────────────────────────────

def step_orient():
    """统一所有面的法线方向"""
    print(f"\n{'='*60}")
    print("  [2.4] Orient 法向统一")
    print(f"{'='*60}")

    faces = ansa.base.CollectEntities(0, None, "FACE")
    print(f"  共 {len(faces)} 个面")

    try:
        result = ansa.base.Orient(faces)
        print(f"  Orient() 返回: {result}")
        return True
    except Exception as e:
        print(f"  Orient 失败: {e}")
        return False


# ─── [2.5] SetPID 分 Part ──────────────────────────────

def step_setpid():
    """设置 Part 归属"""
    print(f"\n{'='*60}")
    print("  [2.5] SetPID 分 Part")
    print(f"{'='*60}")

    faces = ansa.base.CollectEntities(0, None, "FACE")
    parts = ansa.base.CollectEntities(0, None, "ANSAPART")

    if not parts:
        print("  无 Part，跳过")
        return False

    part = parts[0]
    count = 0
    for face in faces:
        try:
            ansa.base.SetEntityPart(face, part)
            count += 1
        except Exception:
            pass

    print(f"  已将 {count}/{len(faces)} 个面分配到 Part")
    return True


# ─── 主流程 ──────────────────────────────────────────────

def main():
    start = time.time()
    phase_times = {}

    print(f"{'='*60}")
    print("  Phase 2: 自动修复执行模块")
    print(f"  时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    # ---- 初始检测 ----
    t0 = time.time()
    print(f"\n{'='*60}")
    print("  初始检测")
    print(f"{'='*60}")
    initial_red = len(get_single_cons_entities())
    colors = count_cons_colors()
    print(f"  红色: {colors['red']}, 黄色: {colors['yellow']}, 蓝色: {colors['blue']}")
    phase_times["初始检测"] = time.time() - t0

    # ---- [2.1] Topo ----
    t1 = time.time()
    step_topo()
    phase_times["Topo"] = time.time() - t1

    # ---- [2.2] 检查 ----
    t2 = time.time()
    remaining = step_check()
    phase_times["检查"] = time.time() - t2

    # ---- [2.3] Paste ----
    t3 = time.time()
    if remaining:
        step_paste(remaining, paste_limit=5.0)
    else:
        print(f"\n  跳过 Paste (无红色边)")
    phase_times["Paste"] = time.time() - t3

    # ---- [2.4] Orient ----
    t4 = time.time()
    step_orient()
    phase_times["Orient"] = time.time() - t4

    # ---- [2.5] SetPID ----
    t5 = time.time()
    step_setpid()
    phase_times["SetPID"] = time.time() - t5

    # ---- 最终检测 ----
    t6 = time.time()
    print(f"\n{'='*60}")
    print("  最终检测")
    print(f"{'='*60}")
    final_red = len(get_single_cons_entities())
    final_colors = count_cons_colors()
    print(f"  红色: {final_colors['red']}, 黄色: {final_colors['yellow']}, 蓝色: {final_colors['blue']}")
    phase_times["最终检测"] = time.time() - t6

    # ---- 汇总 ----
    total_time = time.time() - start
    print(f"\n{'='*60}")
    print("  修复汇总")
    print(f"{'='*60}")
    print(f"  修复前红色边: {initial_red}")
    print(f"  修复后红色边: {final_red}")
    print(f"  减少:         {initial_red - final_red} 条 ({((initial_red-final_red)/max(initial_red,1)*100):.1f}%)")
    print(f"  总耗时:       {total_time:.2f} 秒")
    print()
    for step_name, t in phase_times.items():
        print(f"  {step_name}: {t:.2f}s")
    print(f"{'='*60}")

    # ---- 保存结果 ----
    t7 = time.time()
    print(f"\n{'='*60}")
    print("  保存修复结果")
    print(f"{'='*60}")

    output_ansa = os.path.join(PROJECT_ROOT, "..", "DPW4_wb_no_tail_v03_repaired.igs.ansa")
    try:
        ansa.base.SaveAs(output_ansa)
        print(f"  [OK] 已保存: {output_ansa}")
    except Exception as e:
        print(f"  [FAIL] 保存失败: {e}")

    phase_times["保存"] = time.time() - t7

    # 报告
    report = (
        f"Phase 2 修复报告\n"
        f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"模型: DPW4_wb_no_tail_v03\n"
        f"修复前红色边: {initial_red}\n"
        f"修复后红色边: {final_red}\n"
        f"减少: {initial_red - final_red} 条 ({((initial_red-final_red)/max(initial_red,1)*100):.1f}%)\n"
        f"耗时: {total_time:.2f}s\n"
        f"保存: {output_ansa}\n"
    )

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "repair_report.txt"), "w", encoding="utf-8") as f:
        f.write(report)
    print(f"\n报告: {os.path.join(OUTPUT_DIR, 'repair_report.txt')}")


if __name__ == "__main__":
    import ansa
    from ansa import base
    from ansa import constants
    from ansa import cad
    main()
