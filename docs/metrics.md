# 五维评估指标

## 1. 编译成功率 (Compile Success Rate)

```
分母 = 参数类型可编译的测试数（int/String/int[]/ArrayList 等支持的类型）
分子 = 成功通过 javac 编译的测试数

CSR = compile_passed / compile_total
```

每个测试用例生成独立 `.java` 文件，用 `javac` 编译。  
复杂类型（Node、Map、自定义对象）不参与编译率计算。

**代码**: `eval_five.py:445`

---

## 2. 通过率 (Pass Rate)

```
分母 = 编译成功的测试数
分子 = 在正确版本上运行且输出与预期预言一致的数量

PR = pass_on_correct / compile_passed
```

每个编译成功的测试在**正确版本**上运行，检查返回值是否等于差分测试选出的 oracle。  
抛异常或返回值不匹配都算不通过。

**代码**: `eval_five.py:458`

---

## 3. 缺陷检测率 (Bug Detection Rate)

```
对每个问题：
  遍历所有编译通过的测试
  若至少一个测试满足：
    正确版本 → 输出与 oracle 一致（PASS）
    缺陷版本 → 抛异常或输出与正确版本不一致（FAIL）
  则该缺陷被检出

BDR = detected_bugs / known_bugs
```

每个 QuixBugs 程序已知 1 个缺陷，所以 BDR 为 0% 或 100%。  
跨问题聚合时取平均。

**相关**: `bug_trigger_rate` = bug_inputs / compile_passed（单问题内测试级别的触发比例）

**代码**: `eval_five.py:475-476`

---

## 4. 语句覆盖率 (Line Coverage)

```
line_rate = line_covered / (line_missed + line_covered)
```

JaCoCo `LINE` counter。  
所有编译通过的测试打包为一个 EvalSuite，通过 `-javaagent:jacocoagent.jar` 一次采集。

**代码**: `eval_five.py:334`

---

## 5. 分支覆盖率 (Branch Coverage)

```
branch_rate = branch_covered / (branch_missed + branch_covered)
```

JaCoCo `BRANCH` counter。同一次采集，同一份 XML 报告解析。

**代码**: `eval_five.py:335`
