# clawhunt-2318-ip-quote-verify

ClawHunt #2318（S5-IP-017）最小可验证样品：对模型返回的金句候选做逐字校验、
去重与原文时间戳定位。纯 Python 标准库，无真实接口、无真实数据库，
只用虚构测试数据。

## 做法

- 归一化（`src/quote_verify/normalize.py`）：NFKC 全角半角统一，去标点、
  去空白，去口语填充词（嗯/啊/呃/那个/这个/就是/然后/其实/吧/呢/嘛/哦/哈/呀），
  并保留每个归一化字符在原文中的下标。
- 逐字校验与定位（`src/quote_verify/verify.py` 的 `locate` /
  `verify_candidate`）：在声明的 seq 及其前后各 2 段内，把窗口各段的
  归一化文本按 seq 顺序拼接后做子串匹配，命中位置映射回
  （start_seq、end_seq、段内字符偏移）；跨段逐字原文可保留，
  拼接/改写候选不是窗口内的连续子串，直接丢弃，discard_reason=not_verbatim。
- 时间戳：段带逐字时间戳（char_ms，第 i 个原文字符的起始毫秒）时按逐字
  时间戳算；没有时按段内字数比例估算。
- 去重（`jaccard` / `process_candidates`）：字符级 Jaccard >= 0.8 视为重复，
  只保留排名靠前（rank 最小）的一条；先校验、后去重。
- 写库（`write_kept` / `OutputVersions`）：通过的候选写入
  ip_output_versions（output_type=quote_card），返回保留数与各原因丢弃数，
  供评测脚本使用。`OutputVersions` 是写库函数的内存替身，不连真实数据库；
  生产对接时把行换成 INSERT 即可，字段名与返回值保持不变。

## 一键复跑

```bash
bash setup.sh
```

依次跑 pytest、变异自证、MANIFEST 核验，全部通过打印 `SELFTEST: PASS`。
首次运行如无 pytest，会建本地 `.venv` 并按 `requirements.txt` 安装。
全新克隆验证：HEAD 954ef104 上 `bash setup.sh` 实测 `SELFTEST: PASS`。

## 测试

```bash
python -m pytest -q            # 17 项
python scripts/mutation_check.py
python scripts/make_manifest.py  # 重算 MANIFEST.sha256
```

验收标准对照：

1. 20 条构造候选（逐字、改写、拼接、跨段）中，改写与拼接的全部被丢弃——
   `tests/test_ac1_discard.py`：逐字 8 条全保留（含跨段 2 条），改写 6 条与
   拼接 6 条全部以 not_verbatim 丢弃。
2. 保留候选的 start_ms / end_ms 与虚构样例标注误差不超过 1 秒——
   `tests/test_ac2_timestamps.py`：逐字时间戳用例精确命中（100/600ms）；
   无逐字时间戳时按字数比例估算，与标注 2100/6900ms 的误差各在 100ms 内。
3. 相似度 >= 0.8 的重复候选只保留 1 条——`tests/test_ac3_dedup.py`：
   完全相同、只差一字（Jaccard 0.8667）的候选均判重复；明显不同的保留；
   同一文本多条候选只保留 rank 最小的一条。

## 已知限制

- 填充词表只覆盖列出的 14 个口语词；新填充词须进表，不静默猜。
- Jaccard 按字符集合算，不计词序与词频；同字不同序的短句可能误判重复，
  长句影响小。
- 无逐字时间戳时按字数比例估算，语速不均的段落误差会放大；AC 只要求
  1 秒内，虚构样例满足，真实引擎以逐字时间戳为准。
- 归一化下标映射以 NFKC 折叠后的文本计；含连字等 NFKC 会变长的罕见字符
  时，下标以折叠后文本为准，README 已说明，不静默按原文下标。
- 写库函数用内存替身，不连真实数据库；生产须接真实 ip_output_versions 表。
