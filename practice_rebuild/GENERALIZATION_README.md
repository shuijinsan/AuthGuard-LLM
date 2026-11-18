# AuthGuard-LLM: 外部 Python 认证/授权代码适配补丁 B

本补丁基于 `AuthGuard-LLM-final-audit.zip` 与已提供的阶段 A 补丁制作。只覆盖指定文件，不删除任何六样例或历史实验记录。

## 改造范围

- `llm_detector.py`: 保留旧的 `--case`，增加 `--file`、`--profile`、`--output-dir`。两个模式保持相同模型配置；只在 Invariant 模式添加规则，输出包含 `source_sha256`。修复旧版重复入口导致的额外 `--case` 错误。
- `repair.py`: 保留旧的 `--case`，增加 `--file`、`--profile` 和 `--issue`。仅保存候选补丁、做语法检查，**不执行代码，也不声称修复成功**。
- `profiles.json` / `profile_loader.py`: 分离 challenge-response、session-auth、access-control 三组安全约束。只针对 Python Web 身份认证与授权，不涵盖任意 CWE。
- `external_dataset.py`: 读取 JSONL 样本清单，默认 dry-run。`--run-api` 才真正调用 API。输出逐样本 JSON、CSV 与仅基于明确二分类标签的 Precision / Recall / F1。
- `test_external_adapter.py`: 8 项无需模型 API 的离线测试。

## Windows PowerShell 安装（在项目根目录）

1. 先备份原有 `practice_rebuild/llm_detector.py`、`repair.py`（或者整个目录）。
2. 将补丁压缩包解压到项目根目录（压缩包包含 `practice_rebuild/` 目录）。
3. 验证：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s practice_rebuild -p "test_external_adapter.py" -v
.\.venv\Scripts\python.exe practice_rebuild\llm_detector.py --help
.\.venv\Scripts\python.exe practice_rebuild\repair.py --help
.\.venv\Scripts\python.exe practice_rebuild\external_dataset.py --manifest practice_rebuild\example_external_manifest.jsonl --limit 2
```

第四条只执行 dry-run，不产生 API 调用。若运行其他已有测试请执行：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s practice_rebuild -p "test_*.py" -v
```

## 单份外部代码检测/修复

```powershell
.\.venv\Scripts\python.exe practice_rebuild\llm_detector.py --file C:\path\to\web_auth.py --profile access_control --mode invariant
.\.venv\Scripts\python.exe practice_rebuild\repair.py --file C:\path\to\web_auth.py --profile access_control --mode invariant --issue "Missing authorization check for requested object"
```

这两条会产生 API 调用及费用。必须仅使用可以分享给模型的授权代码。

## 外部数据集清单结构

JSONL 每行一个样例：

```json
{"case_id":"upstream-001","source_dataset":"dataset-name","source_id":"original-id","code_path":"samples/001.py","profile":"access_control","label":true}
```

- `code_path`: 相对于清单文件所在目录的代码文件路径；仅支持 `.py` 源代码。
- `label`: 全局二分类漏洞真值 `true` / `false` / `null`。只在标签可靠且与评测范围匹配时给出布尔标签。未知时填 `null`，不计入 Precision/Recall/F1。
- `profile`: `challenge_response` / `session_auth` / `access_control`。
- `source_dataset` / `source_id`: 保留公开数据集来源用于追溯。
- 不把 `label`、`source_dataset`、文件名或参考补丁发给模型；模型输入只有代码与选定模式的规则。

先校验：

```powershell
.\.venv\Scripts\python.exe practice_rebuild\external_dataset.py --manifest C:\path\to\manifest.jsonl --limit 10
```

真实调用（会产生费用）：

```powershell
.\.venv\Scripts\python.exe practice_rebuild\external_dataset.py --manifest C:\path\to\manifest.jsonl --limit 10 --mode both --run-api
```

## 评价边界

- 漏洞检测数据集：只输入代码，不执行第三方代码。二分类指标仅在真值与任务一致时计算。
- 公开函数级样本可能缺少上下文，模型的安全结论可能无法独立验证。
- `validator.py` 保留原来的三类本地测试，不会拿它给外部补丁评成功。真实外部修复需要该案例自己的复现测试及功能测试，并在受控容器内执行。当前补丁未实现容器执行。
- `syntax_retry.py` 保留原有本地流程；外部候选是否可重试需由用户选定测试策略，不能把重试候选的语法成功视为安全修复成功。
