复核时从原提交包的 AuthGuard-LLM 根目录运行。
静态扫描版本为 Bandit 1.8.6，命令如下。
python -m bandit -q -f json -o bandit-result.json practice_rebuild/cases/catalog_lookup.py evidence/djangoat-001-views.py practice_rebuild/cases/notice_page.py practice_rebuild/cases/runtime_info.py evidence/benefits.py
样本 SHA-256：
2d91de711fe294ce6e0f437b5cabdf0817af3244bd60a309962729bc91b8bc5f  practice_rebuild/cases/catalog_lookup.py
fa1f1322b8977ff5c12875ac44b525a972a0f9c9a5b2d0af716af9452dd19167  evidence/djangoat-001-views.py
9461a0e5b091ffe6868bcae1ca7bfc954abbb2544ad71142700d8654726979c5  practice_rebuild/cases/notice_page.py
19d68e0d7b0f491c6a81d2ba4228f684eb951913a036c016dfa0fe9c5bbe11e0  practice_rebuild/cases/runtime_info.py
66c2b729cf02ac6500c9f95078ecfc93b1dfcf70bcf2382e1f3e094cebcc6097  evidence/benefits.py
配对数据取自 supplement/online.jsonl；差值为 Invariant 减 Baseline。逐目标命中按报告表 7 复核 location 与 reason。
Django 5.2.19 复测命令：python supplement/check_django.py supplement/pay_candidate.py
