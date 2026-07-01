# .vscode 配置说明 — ANSA 二次开发环境

## 目录结构

```
.vscode/
├── settings.json    # VSCode 编辑器与 Python 环境全局设置
├── tasks.json       # 构建/运行任务（Ctrl+Shift+B）
└── launch.json      # 调试配置（F5）
```

---

## 1. settings.json — 编辑器与 Python 环境设置

| 配置项 | 值 | 作用 |
|--------|-----|------|
| `python.defaultInterpreterPath` | `E:\ANSA23.1.1\shared_v23.1.1\win64\python.exe` | 指定 VSCode 默认的 Python 解释器路径 |
| `python.linting.enabled` | `true` | 开启代码检查（高亮潜在错误） |
| `python.linting.pylintEnabled` | `true` | 使用 pylint 作为检查工具 |
| `python.formatting.provider` | `autopep8` | 使用 autopep8 自动格式化代码 |
| `editor.formatOnSave` | `true` | 保存文件时自动格式化 |
| `files.encoding` | `utf8` | 文件默认编码 UTF-8（兼容中文注释） |
| `terminal.integrated.env.windows` | `PYTHONHOME` / `PYTHONPATH` | 终端启动时自动注入 ANSA 环境变量，使独立 Python 能找到标准库 |

**关键说明：**

- `PYTHONHOME` 指向 `shared_v23.1.1/python/win64/`，ANSA 的独立 Python 解释器需要它才能找到标准库（os、sys、json 等）和第三方包（numpy、scipy）。
- 这些环境变量只在 **VSCode 集成终端** 中生效，不影响系统全局。

---

## 2. tasks.json — 构建任务（Ctrl+Shift+B）

### 任务：ANSA: 批处理执行当前脚本

按 `Ctrl+Shift+B` 时执行的任务。

| 配置项 | 值 | 作用 |
|--------|-----|------|
| `command` | `run_ansa.bat` | 执行项目根目录的批处理脚本 |
| `args` | `-b -execpy "load_script: '${file}'"` | 以批处理模式运行 ANSA，加载当前编辑器中的 Python 文件 |
| `options.shell.executable` | `cmd.exe` | **强制使用 cmd.exe** 而非 PowerShell（避免引号被吃掉） |
| `group.kind` | `build`、`isDefault: true` | 将此任务注册为默认构建任务，Ctrl+Shift+B 直接执行 |

### 背后调用链

```
Ctrl+Shift+B
  → cmd.exe /d /c run_ansa.bat -b -execpy "load_script: '当前文件.py'"
    → run_ansa.bat 设置环境变量（PYTHONHOME, ANSA_HOME...）
      → ansa_win64.exe -b -execpy "load_script: '当前文件.py'"
        → ANSA 无界面启动 → 执行 Python 脚本 → 退出
```

---

## 3. launch.json — 调试配置（F5 / Ctrl+F5）

### 配置一：Python: Standalone（无ANSA API）

- **用途**：在不涉及 ANSA API 的纯 Python 脚本中调试（如数据处理、算法测试）
- **使用场景**：脚本中只有 `numpy`、`scipy`、`h5py`，没有 `import ansa`
- **快捷键**：`F5`（调试）/ `Ctrl+F5`（运行）
- **注意**：此模式用独立 Python 执行，`import ansa` 会失败（这是正常的）

### 配置二：ANSA: 执行当前脚本

- **用途**：通过 ANSA 引擎执行脚本（支持 `import ansa`）
- **使用场景**：脚本中有 `from ansa import base` 等 ANSA API 调用
- **切换方式**：打开调试面板（Ctrl+Shift+D）→ 下拉选择 "ANSA: 执行当前脚本" → F5
- **环境变量**：完整注入 ANSA 所需环境（PYTHONHOME、ANSA_HOME、ANSA_DOCS 等）

### 两种模式的对比

| 特性 | Standalone | ANSA 执行 |
|------|-----------|-----------|
| 执行引擎 | 独立 `python.exe` | `ansa_win64.exe` |
| `import ansa` | ❌ 报错 | ✅ 正常 |
| numpy/scipy | ✅ | ✅ |
| 启动速度 | 快 | 慢（需加载 ANSA 引擎） |
| 调试断点 | ✅ 支持 | ❌ 不支持 |
| 快捷键 | F5 | Ctrl+Shift+D 切换后 F5 |

---

## 4. run_ansa.bat — 环境变量包装脚本（项目根目录）

不属于 `.vscode/`，但被 `tasks.json` 调用。作用：在执行 `ansa_win64.exe` 之前设置完整的 ANSA 环境变量。

```batch
set PYTHONHOME=E:\ANSA23.1.1\shared_v23.1.1\python\win64\
set PYTHONPATH=...\Lib
set ANSA_HOME=...\config\
set ANSA_CARDS_HELP=...\config\ANSA_CARDS_HELP\
set ANSA_HELP=...\config\helpfiles\
set ANSA_DOCS=...\docs\
set HDF5_DISABLE_VERSION_CHECK=2
```

**命令行也可直接使用：**
```cmd
.\run_ansa.bat -b -execpy "load_script: 'test_ansa.py'"
```

---

## 5. 常见问题

### Q: Ctrl+Shift+B 后 ANSA 没有输出

ANSA 使用 Windows Console API 写输出，如果通过管道（`|`）重定向会丢失。VSCode 集成终端中直接显示，无需担心。

### Q: 脚本需要 GUI 操作（如 CreateNewAnsaWindow）

批处理模式 `-b` 下 GUI 功能不可用，需要在 ANSA 界面中运行：Scripting → Run Script。

### Q: 引号报错

如果 PowerShell 提示 "无法将 xxx 识别为 cmdlet"，直接用 `run_ansa.bat`：
```powershell
.\run_ansa.bat -b -execpy "load_script: 'test_ansa.py'"
```
