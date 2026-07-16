INTRODUCTION
Bug detection in software systems has always been a challenging
problem within software engineering, which is becoming more
crucial with the prevalence of automatically generated code from
generative AI. Software testing is a widely adopted method of
detecting bugs in programs [23]. If a program fails on a test case,
that test case explicitly identifies a defect within the program. If a
program passes all existing test cases, the program is referred to
as a plausibly correct program, which may still contain tricky bugs
that are challenging to detect [18].
Automated test generation techniques aim to generate test cases
automatically [3, 7]. Nevertheless, conventional automated test gen-
eration methods struggle to generate test oracles (more details in
Section 5). A primary challenge for these methods is that program
specifications are typically expressed in natural languages, which
can be ambiguous and complex to parse automatically to derive
test oracles. Recent studies have revealed the potential of Large
Language Models (LLMs) in the field of automated test genera-
tion [9, 15, 31, 35, 37], due to the strong natural language under-
standing capabilities of LLMs, offering hope for automating the
generation of test oracles.
However, our preliminary experiments show that when we use
the program under test (PUT) and corresponding specification as
prompts to request ChatGPT (a state-of-the-art LLM) to generate
defect-identifying test cases directly, the precision can be as low
as 6.3%. In other words, if the PUT fails on a test case generated
by ChatGPT, in 93.7% of the cases, it is due to errors of the test
case itself (e.g., either the test oracle is incorrect or the test input
is illegal). Our further study reveals that 92.2% out of the 93.7%
cases are due to incorrect test oracles. This is because although
ChatGPT has powerful natural language understanding capabilities
to capture the specification, it falls short in accurate reasoning and
precise computation [11, 33], which are also crucial for test oracle
generation.
Approach: In this paper, we propose AID, an automated test case
generation method designed for tricky bug detection in plausibly
correct programs. AID combines LLMs and differential testing to
accurately accomplish the task of generating both test inputs and
arXiv:2404.10304v1  [cs.SE]  16 Apr 2024




Conference’24, April 2024, Washington, DC, USA
test oracles. The basic framework of AID consists of three steps:
program variants generation, input generation, and differential testing.
In the first two steps, we use LLMs to generate a certain number of
program variants and test inputs. In the third step, we continually
attempt to feed a generated test input to both the PUT and program
variants, searching for inconsistencies in program outputs.
Our preliminary experiments indicate that naive prompts with
LLMs are not applicable due to : ❶Poor correctness of the gener-
ated program variants. LLMs can generate correct programs with
simple tasks based solely on specifications [5], but when we request
LLMs to generate more complex programs (e.g., competition pro-
grams), the correctness tends to be poor, with a large probability
of introducing incorrect variants, affecting the effectiveness of dif-
ferential testing. ❷Poor correctness of the generated test inputs.
LLMs are able to generate legal test inputs with a simple format
(e.g., the legal input may be specified as two integers), but can fail
to generate inputs subjected to certain constraints (e.g., a square
matrix with every row of the matrix being monotonically increas-
ing). Our experiments show that if we request LLM to generate
test inputs directly according to the specified input constraints, the
average illegal test input ratio is 40.1%. An illegal test input makes
no contribution to discovering bugs because the behavior of the
program is undefined in such situations. Even worse, illegal test
inputs could also lead to false positives, meaning that a test case
with illegal input might cause a correctly functioning program to
fail.
To tackle the challenges above, we propose the following three
solutions in AID:
❶PUT-guided program generation. AID provides not only
the specification but also the program under test (PUT) in the
prompt, and then requests LLMs to examine the PUT and generate
a repaired program if necessary. AID then uses existing test cases to
filter out program variants that do not pass these tests. In this way,
AID makes full use of the effective information of the specification,
the PUT, and the existing test cases.
❷Generator-based input generation. AID does not use the
LLMs to generate test inputs directly; instead, AID utilizes the LLMs
to generate an input generator (e.g., a Python script) based on the
input constraints. This approach is inspired by the program-aided
model method [11]. Generating code with LLMs separates logic and
computation, thereby mitigating the limitations in LLM’s reasoning
and computational capabilities.
❸Priority in diversity in differential testing. The generated
program variants by LLMs are likely to have similar defects as the
PUT. To address this problem, we do not adopt the commonly used
majority voting principle (i.e., the most frequent output is consid-
ered correct) to determine the correctness of test outputs during
the differential testing phase. Instead, we propose a counterintu-
itive approach that prioritizes the diversity of test outputs when
determining test oracles.
Evaluation: We use Trickybugs [2, 18] and EvalPlus [16] to eval-
uate the effectiveness of AID. These two datasets contain human-
written and AI-generated buggy programs that are failed to be
detected by the default test suite (a.k.a. plausibly correct programs),
respectively. For Trickybugs, we consider both C++ and Python
programs, while EvalPlus comprises only Python programs.
We compare AID with three state-of-the-art baselines: CHAT,
DPP [15], and APR. The evaluation results show that the test cases
generated by AID achieve the best recall, precision, and F1 score,
outperforming the best baseline by up to 1.80×, 2.65×, and 1.66×,
respectively. In particular, AID achieves F1 scores of 41.3%, 42.35%,
and 51.34% for Trickbugs (C++), Trickybugs (Python), and EvalPlus,
outperforming the state-of-the-art method, which achieves only
24.71%, 34.90%, and 35.76% for these datasets, respectively. With
two program variants, AID’s precision is 69.91%, 78.95%, and 85.09%
respectively, while the state-of-the-art method’s precision is only
26.37%, 40 79%, and 53.54%. Our ablation study also shows that each
component of AID contributes to its final performance.
Contribution: To summarize, this paper makes the following con-
tributions:
• A novel LLM-powered test oracle generation approach. We
propose AID, combining LLM and differential testing for test
case generation for detecting tricky bugs. AID includes three
components: PUT-guided program generation, generator-based
input generation, and diversity-first differential testing. AID fully
utilizes the effective information of the specification, the PUT,
and the existing test cases.
• An extensive evaluation. We use 366 plausible programs from
competition-level coding tasks and 151 plausible programs from
basic coding tasks for evaluation. To our knowledge, our eval-
uation is the most comprehensive in the literature to date. The
evaluation results show that AID achieves the best recall, preci-
sion, and F1 score, outperforming the state-of-the-art by up to
1.80×, 2.65×, and 1.66×.
• A replication package. We have made our code and data pub-
licly available1 to facilitate replication and future improvement.
The remainder of this paper is organized as follows. Section 2
formally defines the targeted problem and defines a category of test
cases. Section 3 describes each component of AID in detail. Section 4
proposes our research questions and conducts a comprehensive
evaluation to answer them. Section 5 summarizes the relevant work.
Section 6 discusses the threats to validity, followed by concluding
remarks in Section 7.
2
