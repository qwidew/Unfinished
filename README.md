# AID Framework

AID（LLM-Powered Automated Test Case Generation）论文复现

---

## 特殊说明

- aid项目没有生成测试方法（具体代码）的流程，只是生成[{input, oracle}]对，因此目前compile rate的评估其实并不严谨
- defects4j与aid方法有很多不兼容的地方，目前我根据和学长的交流和我的理解做了以下决策
  - d4j无已有测试 Te，生成变体阶段的变体仅通过编译检查即视为合格
  - d4j的测试可能包含更复杂的结构，而aid方法生成的测试是一次值的映射，因此这里没有做对更复杂结构的适配，是否需要做相关适配可能还需要考虑
- d4j版本未端到端跑通，可能代码中还有一些问题

---

## 模块

- **aid_reproduce/** — QuixBugs 版本（已验证基本可行）
- **aid_reproduce_d4j/** — Defects4J 版本（未实际运行）

---

## AID方法流水线

#### 变体生成

```
LLM(规约 Summary + 问题源码 PUT) → 修复版 Java 类
  → 编译（javac / ant compile）
  → 通过已有测试 Te 过滤（如有）
  → 合格变体
```

#### 输入生成

```
LLM(规约 + 方法签名) → Python generator
  → subprocess → 大量测试输入
```

#### 差分测试

```
对每个输入:
  跑缺陷版本 input → output0
  跑每个变体 input → vout

  vout ≠ output0?           ← 输出字符串比对（浮点 1e-4 容差）
    记入差异集合

  差异不为空?
    多数投票选 oracle
    生成测试用例 (input, oracle)
```

#### 评估

```
对每个测试用例:
  跑正确版本 → correct_out
  预言匹配正确输出?     → pass
  缺陷版本 ≠ 正确版本?  → detects_bug

  pass + detects_bug → True Positive ✅
  否则              → False Positive ❌

Precision = TP / (TP + FP)
Recall    = TP / 总用例
F1        = 2PR / (P + R)
```

#### 五维指标

| 指标 | QuixBugs | D4J |
|------|----------|-----|
| compile_success_rate | javac 编译测试通过率 | compile 通过率 |
| pass_rate | 测试用例在正确版本上通过的占比 | 同 |
| bug_detection_rate | 至少一个测试检出缺陷 | 同 |
| line_coverage | JaCoCo 语句覆盖率 | defects4j coverage |
| branch/condition_coverage | JaCoCo 分支覆盖率 | defects4j condition coverage |

---

## 运行

#### QuixBugs 版

```bash
cd e:\research\DISTINCT\baseline\essay\aid\framework

# 单问题
python -m aid_reproduce.main --problem gcd --k 4

# 批量
python -m aid_reproduce.main --batch --problem-list gcd quicksort --k 4
```

### D4J 版

需 WSL 环境已安装 D4J：

```bash 在WSL中运行
# WSL 安装
sudo bash aid_reproduce_d4j/wsl/setup_wsl.sh
```

```bash 在windows中运行
cd e:\research\DISTINCT\baseline\essay\aid\framework

# 单 bug
python -m aid_reproduce_d4j.main --bug lang_14 --k 2 --inputs 20

# 列出可用 bug
python -m aid_reproduce_d4j.main --list

# Web 服务
python -m aid_reproduce_d4j.main --server
# 访问 http://localhost:8081
```
