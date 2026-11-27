# ClawHunt #2318 验收证据（S5-IP-017）

样品仓：https://github.com/AWKN-Lab/clawhunt-2318-ip-quote-verify（public，main 分支）
一键复跑：`bash setup.sh`，实测 `SELFTEST: PASS`

## 测试结果（全部实跑，Python 3.12.3，pytest 9.2.0，纯标准库）

- pytest：`17 passed in 0.05s`（见 evidence/pytest-20261127.log）
  - AC1：20 条构造候选逐条校验——逐字 8 条全保留（含跨段 2 条，起止 seq
    分别为 1→2 与 3→4），改写 6 条与拼接 6 条全部以 not_verbatim 丢弃
   （tests/test_ac1_discard.py，4 项）
  - AC2：逐字时间戳用例精确命中（start_ms 100 / end_ms 600）；无逐字
    时间戳时按字数比例估算，与虚构样例标注 2100/6900ms 的误差各 100ms，
    在 1 秒内；末尾字符 end_ms 等于段尾 1000ms
    （tests/test_ac2_timestamps.py，3 项）
  - AC3：完全相同、只差一字（Jaccard 0.8667 >= 0.8）的候选均判重复；
    明显不同的保留；同一文本多条候选只保留 rank 最小的一条
    （tests/test_ac3_dedup.py，4 项）
  - 通用行为：窗口只限声明 seq 前后各 2 段、段内字符偏移、丢弃计数、
    写库行 output_type=quote_card、归一化（全角/填充词）、空候选丢弃
    （tests/test_verify.py，6 项）
- 变异自证：`MUTATION CHECK: PASS`（见 evidence/mutation-20261127.log）
  - A 相原样：17 passed
  - M1 逐字校验条件取反：test_ac1_discard.py 4 failed
  - M2 时间戳比例估算恒返回段首：test_ac2_timestamps.py 1 failed，2 passed
  - C 相原文件 SHA256 未变，原样重跑 17 passed
- MANIFEST：14 个文件，`sha256sum -c MANIFEST.sha256` 全 OK
  （MANIFEST.sha256 自身与 evidence/*.log 不进清单，见 README）
- 全新克隆验证通过：HEAD 954ef1047437fe27fa7fd90685c6cf0bfb0cd3c3 上
  `bash setup.sh` 实测 `SELFTEST: PASS`（2318-clone-verify-20261127.log，
  克隆目录在 ~/.tmp-2318-clone-verify，验完已删）

## 实现要点（与任务描述一致）

- 归一化：NFKC 全角半角统一，去标点、去空白，去 14 个口语填充词，
  保留归一化字符到原文下标的映射。
- 逐字校验：在声明 seq 前后各 2 段的窗口内拼接归一化文本做子串匹配，
  命中位置映射回 start_seq、end_seq、段内字符偏移与 start_ms / end_ms。
- 时间戳：有逐字时间戳按逐字算，无则按段内字数比例估算。
- 去重：字符级 Jaccard >= 0.8 视为重复，只保留 rank 最小的一条；
  先校验、后去重。
- 写库：通过的候选写入 ip_output_versions（output_type=quote_card），
  返回保留数与各原因丢弃数；样品内用内存替身 OutputVersions，不连真实数据库。

## 已知限制

- 填充词表只覆盖列出的 14 个口语词；新填充词须进表，不静默猜。
- Jaccard 按字符集合算，不计词序与词频；同字不同序的短句可能误判重复。
- 无逐字时间戳时按字数比例估算，语速不均的段落误差会放大；AC 只要求
  1 秒内，虚构样例满足，真实引擎以逐字时间戳为准。
- 归一化下标映射以 NFKC 折叠后的文本计；含 NFKC 会变长的罕见字符时，
  下标以折叠后文本为准，不静默按原文下标。
- 写库函数用内存替身，不连真实数据库；生产须接真实 ip_output_versions 表。
