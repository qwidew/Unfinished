EVALUATION
4.1
Research Questions
We aim to answer the following research questions to evaluate AID:
❶(Finding Defects) RQ1: How effective is AID in generating
defect-identifying test cases for plausible programs?
❷(Parameter Analysis) RQ2: How does the number of pro-
gram variants affect the effectiveness of AID?
❸(Ablation Study) RQ3: How do different components con-
tribute to the effectiveness of AID?
We select gpt-3.5-turbo as our language model for evaluation
due to cost considerations. While GPT-4 may offer potentially im-
proved performance, its usage can be prohibitively expensive for
our evaluation purposes. By utilizing gpt-3.5-turbo, we strike
a balance between performance and cost, allowing us to conduct
our evaluation within budget constraints. All experiments are con-
ducted on a Linux server with cores of Intel(R) Xeon(R) CPU E5-2650
2.3GHz and 256GB RAM.
4.2
Dataset
We use two datasets for evaluation: TrickyBugs [2, 17] and EvalPlus [16].
The two datasets are used to evaluate AID’s ability to detect de-
fects in human-written plausible programs and AI-generated
plausible programs, respectively.
In total, we use 366 human-written competition-level plausible
programs and 151 AI-generated basic plausible programs as PUTs
for evaluation. To the best of our knowledge, our experimental scale
is the most comprehensive to date. In comparison, a recent related
work [15] uses 40 basic PUTs and 7 competition-level PUTs for
evaluation, and they use only Python programs for evaluation,
while we consider both C++ and Python, which are the most widely
used programming languages in programming competitions [17].
4.2.1
TrickyBugs. The TrickyBugs dataset comprises hundreds of
coding tasks sourced from a real coding competition platform, At-
Coder, along with thousands of corresponding plausible programs
submitted by real human coding competition participants. Despite
passing the existing test suite, all these plausible programs contain
defects, and the TrickyBugs dataset provides extra test cases that
can discover the defects. We use 251 C++ plausible programs and
115 Python plausible programs from TrickyBugs as the PUTs. Each
PUT is selected randomly from different coding tasks to avoid the
impact of repetitive, similar defects on the evaluation.
4.2.2
EvalPlus. The EvalPlus Dataset is a rigorous evaluation frame-
work for code generation. Similar to TrickyBugs, EvalPlus com-
prises 164 coding tasks with base test cases and extra test cases.
We filtered out programs from the EvalPlus pre-generated LLM
code samples [1] to get buggy plausible programs that pass the base
test cases but fail the extra test cases. At last, the filtered plausible
programs cover 151 coding tasks. Similarly, we randomly selected
one plausible program from each coding task as the PUTs.
4.3
Metrics
In this section, we describe the metrics we select. First, we do not
care about the passed test cases because these test cases simply
repeat the existing behavior of the PUT and almost make no con-
tribution to identifying defects within the PUT.
Therefore, our evaluation focuses on those failed test cases, be-
cause only the failed test cases are possible to identify a defect.
When a failed test case 𝑡∈𝑇𝑓is generated, what concerns us is
whether there is really a defect: If 𝑡∈𝑇𝑐, it is good news, as the test
case 𝑡has correctly identified a defect, and we call it a true positive
(TP); However, if 𝑡∈𝑇𝑤∪𝑇𝑖𝑙𝑙, it is bad news, it is a false alarm due
to the error of the test case, and we call it a false positive (FP).
To determine true positives and false positives, we need to know
the corresponding test oracle and legality of a test input. For the
former, both TrickyBugs and EvalPlus provide canonical programs
for each coding task. We use the canonical programs 𝐶𝑃as the
ground truth mapping 𝑓defined in Section 2.1. i.e., For any legal
input 𝑖𝑛𝑝∈𝐼, the corresponding test oracle (test output) is defined




Conference’24, April 2024, Washington, DC, USA
Table 1: (RQ1) The effectiveness of different methods in finding defects for TrickyBugs and EvalPlus. AID achieves the best
evaluation results in terms of recall, precision, and F1 score. Additionally, AID shows a significant improvement compared to
other methods.
k
TrickyBugs (C++)
TrickyBugs (Python)
EvalPlus
Recall
Precision
F1 score
Recall
Precision
F1 score
Recall
Precision
F1 score
CHAT
-
3.78
6.31
4.27
3.77
8.85
5.29
1.21
8.28
2.12
APR
-
16.46
34.58
22.30
10.20
36.64
15.96
41.39
49.97
45.28
DPP
2
20.96
26.37
23.35
32.54
40.79
36.20
23.36
53.54
32.52
4
19.46
32.22
24.27
28.72
46.32
35.46
23.01
61.16
33.45
6
17.68
41.60
24.81
26.17
53.03
35.05
22.80
72.71
34.71
8
16.31
53.09
24.95
24.41
62.02
35.03
22.55
80.51
35.23
10
15.50
60.80
24.71
23.22
70.26
34.90
22.29
90.36
35.76
AID
2
25.06
69.91
36.90
23.74
78.95
36.51
32.78
85.09
47.33
4
27.74
69.69
39.68
27.17
77.81
40.28
35.35
84.41
49.83
6
28.65
69.45
40.57
28.69
77.81
41.92
36.32
83.85
50.69
8
29.19
69.34
41.09
29.09
77.81
42.35
36.90
83.38
51.16
10
29.38
69.57
41.31
29.09
77.81
42.35
37.14
83.14
51.34
Improvement
Best
80.13% ↑
31.04% ↑
65.57% ↑
10.61% ↓
90.76% ↑
16.99% ↑
66.62% ↑
7.99% ↓
43.57% ↑
Worst
19.56% ↑
165.11% ↑
58.03% ↑
2.24% ↑
12.37% ↑
4.61% ↑
40.33% ↑
58.93% ↑
45.50% ↑
Average
55.73% ↑
62.54% ↑
63.44% ↑
2.01% ↑
43.23% ↑
15.16% ↑
56.56% ↑
17.19% ↑
45.83% ↑
as 𝐶𝑃(𝑖𝑛𝑝). For the latter, the legality of the generated inputs is
checked manually.
Precision. What developers care most is precision, which is
defined as #TP/(#TP + #FP). The lower the precision, the more false
positive test cases a developer need to check before confirming a
true defect. This checking process will be very time-consuming
and labor-intensive, which goes against the original intention of
using automated test generation tools. In summary, precision is
the golden metric determining the practicality of test generation
methods [19].
Recall. Recall is also an important metric for evaluation, which
is defined as #TP/(#TP + #FN). Notice that all PUTs in our dataset
contain defects, thus all negatives are false negatives, so the number
of true positives largely determines the value of recall.
F1 score. F1 score is a metric that combines recall and precision,
which is defined as (2 × #TP × #TP)/(#TP + #FP). Since recall and
precision tend to be inversely related, using just one of them does
not provide a comprehensive evaluation. The F1 score balances
recall and precision, making it a commonly used metric.
4.4
Baseline Methods
We choose the following end-to-end methods as baselines to com-
pare the practical performance with AID.
DirectChatGPT (CHAT). Recent studies [25, 35, 37] have high-
lighted the competitive ability of ChatGPT in generating test cases.
So this baseline is to prompt ChatGPT to generate a test case
𝑡𝑑= (𝑖𝑛𝑑,𝑜𝑢𝑡𝑑) directly. In this context, ChatGPT is provided with
the PUT and specification 𝑆, then it is required to provide a test
input 𝑖𝑛𝑑along with its corresponding test oracle 𝑜𝑢𝑡𝑑.
Differential Prompting Plus (DPP). The most recent related
work is Differential Prompting [15], it is an approach to gen-
erating failure-inducing test cases for PUT without specification.
Differential Prompting first requests ChatGPT to a) infer a pro-
gram intention 𝑆𝑖𝑛𝑓from the provided PUT, and then b) generate
failure-inducing test cases based on the 𝑆𝑖𝑛𝑓. To ensure fairness,
we omit the step of intention inference and use the original specifi-
cation 𝑆as 𝑆𝑖𝑛𝑓. In summary, this baseline is an augmented version
of Differential Prompting, and hence is termed Differential
Prompting Plus (DPP).
DPP also includes three steps: program generation, input gen-
eration, and differential testing. However, each step differs from
AID. In the first two steps, DPP requires LLM to directly generate
programs and inputs. In the third step, DPP employs majority voting
to determine the test oracle.
Automated Program Repair (APR). We add an additional base-
line, which is not a test generation method but an Automated
Program Repair (APR) method. Recent works consider that the
state-of-the-art APR methods are LLM-based APR [14, 34], so we
use gpt-3.5-turbo to repair PUT by directly providing the LLM
with the PUT and the specification, then asking the LLM to reply a
repaired program.
In fact, this is the first step of AID. The reason for adding this
baseline is to demonstrate that though AID indeed relies on the
LLM’s APR capability in the first step, the performance of AID does
not solely derive from APR methods.
Automated program repair and test generation are both methods
for addressing defects in programs. The former aims to directly
fix erroneous parts of the code, while the latter seeks to uncover
defects in programs through testing.




Conference’24, April 2024, Washington, DC, USA
ALL
AID
DPP
0
500
1000
1500
2000
2500
3000
3500
4000
Difficlty
TrickyBugs (C++)
ALL
AID
DPP
0
500
1000
1500
2000
2500
3000
3500
4000
TrickyBugs (Python)
Figure 5: (RQ1) The distribution of the difficulty of coding
tasks. AID is better than DPP in generating test cases for high-
difficulty, logically complex programs.
A critical question for APR methods is that how to discern the
correctness of the plausible repair patches? Actually, it often boils
down to manual verification of the correctness of these plausible
patches one by one, similar to how programmers manually verify
the correctness of failed test cases. In fact, LLM claims that each
repaired program is a successful fix, meaning every repaired plau-
sible program is considered positive, but actually, not all are true
positives. Some repaired programs may still contain the same de-
fects as the PUT or introduce new defects, which are false positives.
With the criteria of false positives and true positives established,
we can calculate precision, thereby allowing the APR method to be
compared with other test generation methods.
4.5
RQ1: Finding Defects
The evaluation result we care about most is the effectiveness of
AID in generating defect-identifying test cases and its comparison
to other methods. We evaluate AID and all three baseline methods
on both two datasets.
Table 1 shows the overall evaluation result. The second column
is the parameter 𝑘that denotes the number of generated program
variants, which is not applicable to CHAT and APR. The next nine
columns are the evaluation results for datasets TrickyBugs (C++),
TrickyBugs (Python), and EvalPlus, respectively.
The first two rows show the effectiveness of CHAT and APR. The
next five rows show the effectiveness of DPP with 𝑘ranging from 2
to 10. Similarly, The next five rows show the effectiveness of AID
with different 𝑘values.
The last three rows show the improvement of AID compared to
DPP, as DPP is the recent state-of-the-art test generation method. We
showcase three distinct comparison manners for comprehensive
and fair comparison: Best, Worst, and Average. “Best” refers to we
select the 𝑘value with highest F1 score for AID and DPP, and com-
pare their recall, precision and F1 score under the selected 𝑘value.
For example, DPP achieves the best F1 score (24.95) for TrickyBugs
(C++) when 𝑘= 8, and AID achieves the best F1 score (41.31) for
TrickyBugs (C++) when 𝑘= 10. So the “Best” row compares the
recall, precision, and F1 score between DPP with 𝑘= 8 and AID with
𝑘= 10; Similarly, “Worst” refers to we select the 𝑘value resulting
in the lowest F1 score for comparison. So in this case, we choose the
performance of DPP with 𝑘= 2 and the performance of AID with
𝑘= 2 to calculate the improvement; “Average” is a straightforward
manner that just computes the average value of all 𝑘values and
uses the average value for comparison.
We first look at the TrickyBugs (C++) dataset. AID (𝑘=10) achieves
the best F1 score among all the methods, significantly surpassing
that of the second best method DPP. Specifically, regardless of re-
call, precision, or F1 score, even AID’s worst performance exceeds
DPP’s best performance. Under the “Best”, “Worst”, and “Average”
comparison manners, the F1 score of AID achieves improvements
of 65.57%, 58.03%, and 63.44%, respectively. The precision of AID
achieves an improvement up to 165.11%. The recall of AID achieves
an improvement up to 80.13%.
Then we look at the TrickyBugs (Python) dataset. AID (𝑘=10) still
achieves the best F1 score, and the improvement over DPP is 4.61%
to 16.99%. Despite the modest increases in F1 score and recall of
AID on this dataset, the improvement in precision is still significant,
reaching 12.36% to 90.76%.
Last is the EvalPlus dataset. AID (𝑘=10) still achieves the best F1
score, and the improvement over DPP is 43.57% to 45.83%. The APR
method shows a good performance, this may be because the defects
in plausible programs within EvalPlus are more obvious and easier
to fix. The recall of AID is lower than APR, but the precision of AID
still shows a significant improvement of 55.29% over APR, and an
improvement of -7.99% to 58.93% over DPP.
Finding 1: AID shows superior performance on both
human-written and AI-generated plausible programs. The
recall, precision, and F1 score of AID outperform the exist-
ing state-of-the-art test generation method DPP by up to
1.80×, 2.65×, and 1.66×, respectively.
To better understand why the improvement differs among the
three datasets, we show the difficulty distribution of the coding
tasks corresponding to the PUTs in Figure 5. On the X-axis, “ALL”
represents the distribution of difficulty for the coding tasks corre-
sponding to all PUTs in the dataset; “AID” represents the distribu-
tion of difficulty for the coding tasks corresponding to the PUTs
that AID achieves an average precision more than 50% on, and “DPP”
represents the same meaning for DPP. This figure shows that the
overall difficulty of TrickyBugs (C++) is higher than that of Trick-
yBugs (Python). And for TrickyBugs (C++), the coding tasks that
AID achieves a precision higher than 0.5 on is more difficult than
that of DPP, which indicates that AID shows better performance
for difficult, logic complex programs. For TrickyBugs (Python), the
difficulty distribution of the coding tasks that AID and DPP achieve
a precision higher than 0.5 on is similar, which is expected be-
cause most of the problems in the TrickyBugs (Python) are of low
difficulty, hence the performance of the two methods are similar.
We conducted a detailed examination of three datasets. Intuitively,
TrickyBugs (C++) is more challenging than EvalPlus, and EvalPlus
is more challenging than TrickyBugs (Python). This explains the
varying degrees of improvement AID achieved on different datasets.
We will show more evidence in Section 4.7.




Conference’24, April 2024, Washington, DC, USA
2
3
4
5
6
7
8
9
10
# Program Variants (k)
30
40
50
60
70
80
90
100
110
Number
DPP #TP
DPP #FP
AID #TP
AID #FP
(a) Impact of 𝑘on #TP and #FP
2
3
4
5
6
7
8
9
10
# Program Variants (k)
0.3
0.4
0.5
0.6
0.7
Value
DPP precision
DPP F1 score
AID precision
AID F1 score
(b) Impact of 𝑘on P and F
Figure 6: (RQ2) Impact of the number of generated program
variants 𝑘. As the value of 𝑘changes, AID consistently main-
tains stable and excellent precision and F1 scores.
Finding 2: AID is more suitable for the PUTs with complex
logic. AID achieves more significant improvement over DPP
on the PUTs with more complex logic.
4.6
RQ2: Parameter Analysis
To better understand how 𝑘affects the effectiveness of AID and
DPP, We show the number of false positives, the number of true
positives, precision, and F1 score as line graphs with changes in 𝑘.
Figure 6a shows how the average number of true positives and
false positives change with the increase of 𝑘. The blue lines belong
to DPP and the red lines belong to AID. The lines with circle markers
represent the number of true positives, the larger the better; The
lines with triangle markers represent the number of false positives,
the smaller the better. We can see that the number of true positives
and false positives of DPP and AID follow two different paradigms
with the change of 𝑘: For DPP, both the number of true positives
and false positives decreases as 𝑘increases, and the magnitude of
this change is relatively large; whereas for AID, the number of true
positives and false positives increases with the increase of 𝑘, and
the magnitude of this change is relatively small.
Similarly, in Figure 6b blue lines represent DPP and red lines AID.
Circle markers represent precision and triangle markers represent
F1 score, both being the larger the better. We can see that AID
consistently maintains a stable and excellent F1 score and precision,
and performs better than DPP across any 𝑘values. On the other
hand, the precision of DPP fluctuates significantly with changes in
the 𝑘value, while the F1 score remains at a low value.
We can further understand AID’s performance by referring to
Table 1 again. It can be seen that regardless of the dataset, AID
consistently maintains stable and excellent precision. In most
cases, even AID’s worst precision is higher than all other methods,
and as the value of 𝑘changes, the precision of AID remains stable.
For different datasets, AID’s precision remains in a stable and excel-
lent range of 69.3% to 85.1%, while DPP’s precision is in an unstable
range of 26.4% to 90.4%, with significant changes as the value of
𝑘varies. APR’s precision is consistently lower, ranging from 34.6%
to 50.0%. And CHAT’s precision is unacceptably low, ranging from
6.3% to 8.9%.
As we mentioned in Section 4.3, precision is the golden metric for
practicability, and AID’s performance in precision shows significant
potential for practical application.
Finding 3: As the number of generated program variants
increases, the number of false positives and true positives
of AID also increases, but AID’s precision and F1 score
always remain stable and excellent, which implies its sig-
nificant potential for practical application.
4.7
RQ3: Ablation Study
In this section, we further explore the contributions of different
components to the performance of AID. We take the evaluation
results of TrickyBugs (C++) for the ablation study, as AID shows
the most significant improvement in this dataset. Table 2 shows
the result of the ablation study. “ProGen”, “InpGen”, and “DiffTest”
represent patterns to perform program variants generation, input
generation, and differential testing, respectively.
For program generation, “Basic” is the pattern of DPP, requesting
the LLM to generate a correct program solely according to speci-
fication; “Filtered” represents retaining only those programs that
passed the existing test cases from the program variants generated
in “basic” pattern; “Ours” is our PUT-guided program generation
(see Section 3.1). For input generation, “Basic” is the pattern of
DPP, requesting the LLM to generate a test input directly accord-
ing to specification and PUT; “Ours” is our generator-based input
generation (see Section 3.2). For differential testing, “Basic” is the
pattern of DPP, which follows the majority voting rule to determine
the test oracle; “Ours” is our diversity-first differential testing (see
Section 3.3). Pattern 1 is actually the result of DPP, and Pattern 6 is
actually the result of AID.
By comparing Pattern 1 and Pattern 2, we find that there is not
much difference in their performance. This indicates that using
existing test cases to filter program variants is not a major reason
why AID performs better than DPP.
By comparing Pattern 1 and Pattern 3, we find that diversity-
first differential testing can effectively improve performance. This




Conference’24, April 2024, Washington, DC, USA
Table 2: (RQ3) Ablation study. “ProGen”, “InpGen”, and “DiffTest” represent the patterns to perform program variants generation,
input generation, and differential testing, respectively. “R”, “P”, and “F” represent recall, precision, and F1 score, respectively.
Each component contributes to the good performance of AID.
Pattern
ProGen
InpGen
DiffTest
k=2
k=4
k=6
k=8
k=10
R
P
F
R
P
F
R
P
F
R
P
F
R
P
F
1
Basic
Basic
Basic
.21
.26
.23
.19
.32
.24
.18
.42
.25
.16
.53
.25
.16
.61
.25
2
Filtered
Basic
Basic
.20
.27
.23
.19
.34
.24
.17
.45
.25
.16
.50
.25
.16
.48
.24
3
Filtered
Basic
Ours
.23
.60
.33
.22
.59
.32
.22
.59
.32
.22
.59
.32
.22
.59
.32
4
Ours
Basic
Ours
.22
.48
.30
.24
.47
.32
.24
.47
.32
.25
.47
.32
.25
.47
.32
5
Filtered
Ours
Ours
.26
.76
.38
.26
.76
.38
.26
.76
.38
.26
.76
.38
.26
.76
.38
6
Ours
Ours
Ours
.25
.70
.37
.28
.70
.40
.29
.69
.41
.29
.69
.41
.29
.70
.41
is expected because the filtered programs can efficiently capture
valuable inputs using this method.
By comparing Pattern 3 and Pattern 5, we find that generator-
based input generation is crucial for improving recall and precision.
This is reasonable because obtaining failure-triggering inputs is
fundamental to generating defect-identifying test cases while pro-
ducing inputs with a high validity rate is key to improving precision.
Finally, we explore Patterns 3, 4, and 6 together. It can be ob-
served that when the value of 𝑘is small, using PUT-guided program
generation without high-quality generated test inputs (Pattern 5)
may somewhat diminish the effectiveness. This is because the pro-
gram variants generated this way are more likely to share the same
defects as the PUT, thereby reducing recall, and the proportion of
false positives due to illegal test inputs increases, which in turn re-
duces precision. The larger the value of 𝑘, the less pronounced this
negative impact is, as larger 𝑘values lead to more consistent quality
in program variants. However, if PUT-guided program generation
is combined with high-quality generated test inputs (Pattern 6),
the performance can be further enhanced compared to Pattern 3
and Pattern 5. In this pattern, there will not be many false posi-
tives due to illegal test inputs, and compared to direct generation,
PUT-guided program generation is more adept at generating useful
program variants for logically complex PUTs, thereby improving
both recall and precision.
To better understand how PUT-guided program generation influ-
ences the performance of AID, we show the problem-level average
passing rate of the generated program variants on base test cases
and extra test cases in Figure 7. Here low difficulty represents half of
the PUTs that are of lower difficulty, while high difficulty represents
another half of the PUTs that are of higher difficulty. Base tests
represent the existing test suite, and if a program variant passes the
base tests, we can say that it introduces no defect under the scope
of the existing test suite; Extra tests represent the defect-identifying
test cases for the PUTs, and if a program variant passes the extra
tests, this program variant is actually one that free of the original
defect within the PUT.
First, we look at the base tests. Although a program variant
that passes the base test does not necessarily contribute to find-
ing defects, a program variant that fails the base tests inevitably
introduces new defects, which will significantly reduce the recall
low
high
Difficulty
0.0
0.2
0.4
0.6
0.8
1.0
Value
Passing rate on base tests
AID
DPP
low
high
Difficulty
0.0
0.2
0.4
0.6
0.8
1.0
Passing rate on extra tests
AID
DPP
Figure 7: (RQ3) The problem-level average passing rate of
the generated program variants on base test cases and extra
test cases, grouped by difficulty.
and precision of the final results. For the low-difficulty PUTs, the
passing rate of AID’s program variants is already much higher than
that of DPP. For the high-difficulty PUTs, AID’s program variants
still maintain a relatively high passing rate, while almost all of DPP’s
program variants fail to pass the base tests. This result shows how
PUT-guided program generation contributes to AID’s precision.
Then, we look at extra tests. Program variants that pass the extra
test are very valuable as they can produce correct test oracles for
defect-triggering test inputs during the differential testing, thus
providing an opportunity to obtain a true positive test case. For
the low-difficulty PUTs, the passing rate of AID’s program variants
is a little lower than that of DPP. However, AID’s diversity-first
differential testing does not need many program variants that have
passed extra tests; just one is likely enough to successfully find
defects. For the high-difficulty PUTs, the passing rate of AID’s
program variants is higher than that of DPP, which aligns with the
conclusion we obtain from Figure 5 that AID is better at finding
defects for PUTs with complex logic than DPP. This result shows
how PUT-guided program generation contributes to AID’s recall.




Conference’24, April 2024, Washington, DC, USA
Finding 4: Each component of AID (PUT-guided program
generation, generator-based test generation, and diversity-
first differential testing) contributes to its performance.
5
