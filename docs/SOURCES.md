# 数据来源与样本定位

## 公开标注与源码

认证与授权实验采用 [Real-Vuln-Benchmark](https://github.com/kolega-ai/Real-Vuln-Benchmark) 的标注。[DjanGoat](https://github.com/Contrast-Security-OSS/DjanGoat) 正例按文件送入模型，评估时再对应到文件中的目标函数和行号。四个指定负目标分别来自 [DVBLab](https://github.com/mamgad/DVBLab)、[PyGoat](https://github.com/kolega-ai-dev/realvuln-pygoat)、[Healthcare Clinic Django](https://github.com/kolega-ai-dev/vc-claude-code-seeded-v2-healthcare-clinic-django) 和 [HR Payroll Django](https://github.com/kolega-ai-dev/vc-claude-code-seeded-v2-hr-payroll-django)。

以下文件均位于 `practice_rebuild/external_eval/realvuln/`。

| 文件 | 用途 |
| --- | --- |
| `authentication_findings.json`、`source_inventory.json` | 回查公开标注与正例源码；清单记录目标函数、行号与源码摘要。 |
| `djangoat_external_manifest.jsonl` | 按文件组织正例输入；同一份源码可以对应多个标注编号。 |
| `negative_source_inventory.json` | 回查负例的上游文件、提交版本与摘要。 |
| `negative_eval/negative_manifest.jsonl` | 将上游负目标编号对应到包内实际送检的 Python 文件。`code_path` 相对于该清单所在目录。 |

## Local fixtures and generated candidates

本地认证样例位于 `practice_rebuild/cases/`，预设条件见 `practice_rebuild/case_labels.json`。通用 Web 对照包含参数绑定查询、固定模板和固定程序调用。配对计时所用五个文件及去注释方法见 `supplement/paired_review.py`，每次调用的模式、样本编号、轮次、耗时和模型返回值见 `supplement/online.jsonl`。

早期模型候选位于 `practice_rebuild/results/repairs/`。后续支付候选及生成记录为 `supplement/pay_candidate.py` 和 `supplement/pay_candidate.json`；生成的 Web 函数及生成记录为 `supplement/web_helpers.py` 和 `supplement/web_helpers.json`。
