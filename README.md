# Phase 1 & Phase 2 脚本说明文档

## 文件清单

| 文件 | 阶段 | 用途 |
|------|------|------|
| `detect_free_edges.py` | Phase 1 | 几何检测 — 运行 7 项 Geometry Checks |
| `auto_repair.py` | Phase 2 | 自动修复 — 按标准流程消除红色自由边 |

---

## 一、操作手册

### 1.1 环境要求

- ANSA 23.1.1 已安装
- Python 3.8（ANSA 自带）
- IGS/STEP 几何文件
- VSCode（可选，用于编辑和快捷运行）

### 1.2 运行方式

**方式 A：VSCode 快捷键（推荐）**

| 步骤 | 操作 |
|------|------|
| 1 | 在 VSCode 中打开 `detect_free_edges.py` 或 `auto_repair.py` |
| 2 | 按 `Ctrl+Shift+B` |
| 3 | 等待 ANSA 批处理执行完毕，查看控制台输出 |

**方式 B：命令行**

```bash
cd e:\BZGC_1_CRM-WB-Unstructured_Mesh_ADF-Pre-Solver-Post\recode

REM Phase 1 — 检测
run_ansa.bat -b -i ..\DPW4_wb_no_tail_v03.igs ^
             -execpy "load_script: 'detect_free_edges.py'"

REM Phase 2 — 修复
run_ansa.bat -b -i ..\DPW4_wb_no_tail_v03.igs ^
             -execpy "load_script: 'auto_repair.py'"
```

**方式 C：ANSA GUI 内执行**

```
ANSA → File → Run Python Script → 选择 geometry_check.py
```

> 注意：`geometry_check.py` 是 Phase 1 的 GUI 版本，结果输出到 Python Console 并弹出消息框。

### 1.3 输入/输出

| 脚本 | 输入 | 输出 |
|------|------|------|
| `detect_free_edges.py` | ANSA 已加载的几何模型（通过 `-i` 传入 `.igs`） | 控制台报告 + `test_results/free_edge_report.txt` + `test_results/free_edge_report.json` |
| `auto_repair.py` | 同上 | 控制台输出 + `test_results/repair_report.txt` |

### 1.4 输出文件路径

```
E:\BZGC_1_CRM-WB-Unstructured_Mesh_ADF-Pre-Solver-Post\
├── recode\
│   ├── detect_free_edges.py    ← Phase 1 脚本
│   ├── auto_repair.py          ← Phase 2 脚本
│   ├── geometry_check.py       ← Phase 1 GUI 版
│   └── run_ansa.bat            ← 环境变量包装脚本
├── test_results\
│   ├── free_edge_report.txt    ← Phase 1 文本报告
│   ├── free_edge_report.json   ← Phase 1 结构化数据
│   └── repair_report.txt       ← Phase 2 修复报告
└── DPW4_wb_no_tail_v03.igs     ← 输入几何文件
```

---

## 二、Phase 1：detect_free_edges.py 原理

### 2.1 目标

运行 ANSA Geometry Checks 面板中的全部 7 项检查，识别几何缺陷。

### 2.2 检查项与含义

| 检查项 | ANSA 类名 | 含义 | 颜色 |
|--------|----------|------|------|
| SingleCons | `base.checks.geometry.SingleCons` | 红色自由边 — 面与面之间有缝隙，未共享边 | 🔴 |
| CollapsedCons | `base.checks.geometry.CollapsedCons` | 塌陷边 — 退化的零长度边 | ⚫ |
| Cracks | `base.checks.geometry.Cracks` | 裂纹 — 面内的裂缝 | ⚪ |
| NeedleFaces | `base.checks.geometry.NeedleFaces` | 针状面 — 细长三角形面 | ⚪ |
| OverlapFaces | `base.checks.geometry.OverlapFaces` | 重叠面 — 两个面重叠在一起 | ⚪ |
| TripleCons | `base.checks.geometry.TripleCons` | 蓝色三边汇聚 — 三条边共享同一边界 | 🔵 |
| UncheckedFaces | `base.checks.geometry.UncheckedFaces` | 未检查面 — 未被任何 check 覆盖的面 | ⚪ |

### 2.3 调用链

```
main()
  ├── base.CollectEntities(0, None, "FACE")     ← 获取面
  ├── base.CollectEntities(0, None, "CONS")     ← 获取边
  │
  ├── run_check("SingleCons")                   ← 逐个运行检查
  │     ├── checks.geometry.SingleCons()        ← 创建检查对象
  │     ├── check.execute(EXEC_ON_ALL,           ← 执行：全部实体、清除旧结果、始终报告
  │   │                 CLEAR_OLD,
  │   │                 REPORT_ALWAYS)
  │     └── report.issues[].entities            ← 提取有问题的实体列表
  │
  ├── 输出控制台报告
  ├── 写入 free_edge_report.txt                 ← 文本报告
  └── 写入 free_edge_report.json               ← 结构化 JSON
```

### 2.4 关键参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `deck` | `0`（几何） | CollectEntities 的求解器参数，0 表示纯几何实体 |
| `container` | `None` | 搜索范围，None 表示搜索整个数据库 |
| `EXEC_ON_ALL` | 常量 | 对所有实体执行检查 |
| `CLEAR_OLD` | 常量 | 执行前清除旧检查结果 |
| `REPORT_ALWAYS` | 常量 | 始终生成报告 |

---

## 三、Phase 2：auto_repair.py 原理

### 3.1 目标

按照《标准过程定义》3.0.1 → 3.0.4 的修复流程，自动消除红色自由边：

```
初始检测 (75条)
  → [2.1] Topo 全局融合
  → [2.2] 条件判断（还剩多少？）
  → [2.3] Paste 逐对缝合
  → [2.4] Orient 法向统一
  → [2.5] SetPID 分 Part
  → 最终验证
```

### 3.2 各步骤详解

#### [2.1] 全局 Topo 融合

| 项目 | 内容 |
|------|------|
| 调用函数 | `base.Topo()` |
| 参数 | 无参数（全局操作） |
| 说明 | 在全局公差范围内，自动合并相邻的 CONS。面之间的微小间隙在此步骤中被消除。 |
| 公差 | ANSA 全局默认公差（通常 0.01–0.1mm） |
| 效果 | 大量红色自由边在此步被消除（实测 75→15） |

#### [2.2] 条件判断

| 项目 | 内容 |
|------|------|
| 调用函数 | `base.checks.geometry.SingleCons().execute()` |
| 辅助函数 | `base.CountRedCons()`, `base.CountYellowCons()`, `base.CountBlueCons()` |
| 说明 | 重新检测剩余红色边数量。如果为 0 则跳过后续步骤。 |

#### [2.3] Paste 逐对缝合

| 项目 | 内容 |
|------|------|
| 核心函数 | `base.ConsPaste(cons1, cons2)` |
| 辅助函数 | `find_nearest_free_edge()` |
| 缝合距离阈值 | `paste_limit = 5.0`（单位：mm） |
| 说明 | 对 Topo 未能合并的边，自动寻找最近的配对边进行人工缝合。`find_nearest_free_edge()` 通过计算 CONS 端点之间的欧氏距离，找到最接近的另一条自由边。 |

`find_nearest_free_edge()` 原理：

```
输入: 一条红色自由边 A
  ↓ 解析 A 的起点坐标 p1、终点坐标 p2
  ↓ 遍历所有其他红色自由边 B
    ↓ 解析 B 的起点 osp、终点 oep
    ↓ 计算 min(d(p1,osp), d(p1,oep), d(p2,osp), d(p2,oep))
  ↓ 返回距离最近且 < paste_limit 的边
输出: 配对边 B / None
```

#### [2.4] Orient 法向统一

| 项目 | 内容 |
|------|------|
| 调用函数 | `base.Orient(faces)` |
| 参数 | 所有 FACE 实体的列表 |
| 说明 | 统一所有面的法线方向朝外。修复过程中可能产生法向不一致，此步骤确保所有面的法向一致。 |

#### [2.5] SetPID 分 Part

| 项目 | 内容 |
|------|------|
| 调用函数 | `base.SetEntityPart(entity, part)` |
| 参数 | 每个 FACE + 目标 Part |
| 说明 | 将所有面分配到同一个 Part 下（当前版本为简单分配，后续可扩展为按几何特征分组）。 |

### 3.3 完整调用链

```
main()
  ├── get_single_cons_entities()         ← 初始检测
  │     └── SingleCons().execute()
  │
  ├── step_topo()                        ← [2.1]
  │     ├── CountRedCons()
  │     ├── base.Topo()                  ← 全局拓扑融合
  │     └── CountRedCons()               ← 对比前后
  │
  ├── step_check()                       ← [2.2]
  │     └── get_single_cons_entities()   ← 重新检测
  │
  ├── step_paste(remaining, 5.0)         ← [2.3]
  │     ├── find_nearest_free_edge()     ← 找最近邻配对
  │     └── base.ConsPaste(c1, c2)       ← 缝合
  │
  ├── step_orient()                      ← [2.4]
  │     ├── CollectEntities(0, None, "FACE")
  │     └── base.Orient(faces)           ← 法向统一
  │
  ├── step_setpid()                      ← [2.5]
  │     ├── CollectEntities(0, None, "FACE")
  │     ├── CollectEntities(0, None, "ANSAPART")
  │     └── base.SetEntityPart(face, part)
  │
  ├── get_single_cons_entities()         ← 最终验证
  └── 输出报告
```

### 3.4 参数汇总

| 参数 | 默认值 | 所在步骤 | 说明 |
|------|--------|---------|------|
| `paste_limit` | `5.0 mm` | [2.3] | Paste 缝合的最大搜索距离。超过此距离的边对不会被自动缝合。 |
| `deck` | `0`（几何） | 全部 | ANSA 求解器编号，0=纯几何 |
| `container` | `None` | 全部 | 实体搜索范围，None=全数据库 |
| `Topo 公差` | ANSA 全局默认 | [2.1] | 由 ANSA 内部配置决定 |

### 3.5 预期效果

测试结果（DPW4 翼身组合体模型）：

| 指标 | 修复前 | 修复后 |
|------|--------|--------|
| 红色自由边 | 75 条 | 5 条 |
| 黄色共享边 | 1 条 | 44 条 |
| 修复率 | — | **93.3%** |

剩余 5 条为模型外边界（机翼轮廓、后缘等），属于正常边界。

---

## 四、ANSA 23.1.1 API 参考

### 4.1 实体获取

```python
# 获取面/边/点/Part
base.CollectEntities(deck=0, container=None, search_types="FACE")
base.CollectEntities(0, None, "CONS")
base.CollectEntities(0, None, "POINT")
base.CollectEntities(0, None, "ANSAPART")
```

### 4.2 几何检查

```python
# 创建检查对象
check = base.checks.geometry.SingleCons()
check = base.checks.geometry.TripleCons()
check = base.checks.geometry.CollapsedCons()

# 执行检查
reports = check.execute(
    check.EXEC_ON_ALL,    # 检查全部
    check.CLEAR_OLD,      # 清除旧结果
    check.REPORT_ALWAYS   # 始终报告
)

# 提取实体
for report in reports:
    for issue in report.issues:
        entities = issue.entities
```

### 4.3 修复操作

```python
# Topo 全局融合
base.Topo()

# 缝合两条边
base.ConsPaste(cons1, cons2)

# 统一法向
base.Orient(faces)

# 分配 Part
base.SetEntityPart(face, part)

# 统计
base.CountRedCons()
base.CountYellowCons()
base.CountBlueCons()
```

### 4.4 实体属性读取

```python
# 读取 card 字段值
vals = entity.get_entity_values(deck=1, fields=['ID', 'Length', 'Start Point'])
eid = vals['ID']
length = vals['Length']
sp = vals['Start Point']
```

---

## 五、常见问题

| 问题 | 原因 | 解决 |
|------|------|------|
| `ModuleNotFoundError: No module named 'ansa'` | 用系统 Python 而非 ANSA 自带的 Python 运行 | 必须通过 `run_ansa.bat` 或 ANSA GUI 执行 |
| `CreateNewAnsaWindow returned NULL` | batch 模式下无法创建 GUI 窗口 | 使用 `-i` 参数让 ANSA 启动时加载文件 |
| Paste 后红色边未减少 | 两条边距离超过 `paste_limit`，或 ANSA 判定它们不可缝合 | 增大 `paste_limit`，或手动在 GUI 中缝合 |
| Topo 后红色边反而增加 | 几何复杂度过高，Topo 误拆分 | 减小全局公差，或手动干预 |
