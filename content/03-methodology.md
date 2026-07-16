METHODOLOGY
The overall framework of AID is illustrated in Figure 2. AID takes
the PUT, the existing test suite 𝑇𝑒, and the specification 𝑆as input,
and the output is a test case (𝑖𝑛,𝑜𝑢𝑡).
The workflow of AID can be divided into three steps: program
variants generation, test input generation, and differential testing.
The following subsections will detail these steps respectively.
3.1
Program Variants Generation
The first step of AID is generating program variants of the PUT,
which are subsequently used in differential testing. AID employs
PUT-guided program generation in this step. As illustrated in
Figure 3, AID provides both the program specification and the
PUT to the LLM, prompting it to determine if defects exist in the
PUT according to the specification. If the LLM thinks a defect exists,
then the LLM is requested to repair it and produce a repaired version
of the program. This repaired version serves as our desired program
variant.
The advantage of PUT-guided program generation lies in effec-
tively utilizing the useful information in the program specification
and the PUT. As the PUT is a plausible program, it inherently pos-
sesses a certain degree of correctness (at least, the behaviors of the
plausible programs are correct across the input scope of all existing
test cases). Generating program variants based on the PUT yields
higher correctness compared to generating variants directly from




Conference’24, April 2024, Washington, DC, USA
Diversity-first Differential Testing
①PUT-guided
program generation
Specification
PROBLEM DESCRIPTION:
Give three numbers A, B and 
C, determine whether (A,B,C) 
is a permutation of (5,7,5).
INPUT CONSTRAINTS:
1≤A,B,C≤10
Existing
Test Suite
INPUT
OUTPUT
5 7 7
No
5 5 7
Yes
5 6 7
No
7 5 5
Yes
L = list(map(int,input().split())) 
print('YES' if L.sum()==17 else 'NO')
Program Under Test
LLM
Program Variants
②filtering
Program Variants 
(filtered)
Specification
PROBLEM DESCRIPTION:
Give three numbers A, B and 
C, determine whether (A,B,C) 
is a permutation of (5,7,5).
INPUT CONSTRAINTS:
1≤A,B,C ≤10
③generating
input generator
Input Generator
for i in range(100):
with open(f'test{i}.in') as file:
a,b,c=randint(1,10),randint(1,10),randint(1,10)
file.write(f'{a} {b} {c}')
④running 
generator
Test Inputs
Program Variants Generation
Test Inputs Generation
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,7,5] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sum()==17 else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sum()==16 else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sum()==15 else 'NO')
Program Under Test
Program Variants
Test 
Input
'YES'
Test
Oracle
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sort()==[5,5,7] else 'NO')
L = list(map(int,input().split())) 
print('YES' if L.sum()==17 else 'NO')
Program Under Test
'YES'
'NO'
'YES'
'YES'
Figure 2: Overview of AID.
**INSTRCUTION**:
You are a professional coding competition participant, 
skilled at identifying bugs and logic flaws in code.
You will receive a description of a coding problem, 
and a piece of code attempting to solve the problem.
Your task is to find whether there is any bug or logic 
flaw in the code, if any, please repair the code.
Please reply with ONLY the COMPLETE REPAIRED CODE 
(rather than code fragments) without any other content.
**PROBLEM DESCRIPTION**:
{The specification of the coding task}
**CODE**:
{Source code of PUT}
Figure 3: Prompt for generating program variants.
the specification, and this approach is less likely to introduce new
defects. We will substantiate this viewpoint in Section 4.7
It is crucial to ensure that the program variants do not introduce
new defects, as the correctness of these program variants during
the subsequent differential testing process plays a pivotal role in
constructing the test oracle. To achieve this goal, we also employ the
existing test suite 𝑇𝑒to filter the generated program variants: only
those program variants that have successfully passed all test cases
of 𝑇𝑒are utilized in the subsequent step of differential testing. This
filtering step effectively utilizes the useful information of existing
test cases.
3.2
Test Input Generation
The second step of AID involves the generation of test inputs, which
are employed in the following differential testing step. The most
significant challenge in this step is to ensure the legality of the
generated test inputs. Only when the test input is legal can the
discrepancy in the outputs of different program variants in the
differential testing step identify a functional defect.
AID uses generator-based input generation in this step. AID
requests LLM to create a random test input generator, then produces
test inputs by executing the generator. In our approach, we specify
the generator to be a Python script. The prompt used is shown
in Figure 4. We can also provide a library for the LLM to use by
**INSTRCUTION**:
The following is a description of a coding problem, 
please write an input generator for this problem (DO NOT 
generate outputs).
The generated inputs should meet the input constraints of 
the problem description.
Please reply with ONLY the code without any other content.
You can use the python library {library name} if 
necessary, here are some examples of how to use the
library, which may be helpful:
{Few-shot examples to use the library}
**PROBLEM DESCRIPTION**:
{The specification of the coding task}
Figure 4: Prompt for generating test input generator.
providing few-shot learning examples. LLM can efficiently learn
the primary usage of these libraries. The chosen library can easily
be adjusted by modifying the prompt.
The generator-based input generation is inspired by the program-
aided language model (PAL) [11]. LLM lacks coherent, logical rea-
soning abilities [11, 30, 33], so methods such as chain-of-thoughts [33]
are required to guide LLM through multi-step logical thinking. In
competition-level coding tasks, a legal input needs to satisfy several
constraints, and it is challenging for LLM to solve and obtain a test
input that meets all constraints. However, if we request the LLM to
translate constraints into code one by one, the code can combine
all constraints and produce legal test inputs. In Section 4.7 we will
show the advantage of this technique.
Another benefit of employing generator-based input generation
is the potential for cost savings. This approach is economical be-
cause a random input generator can be generated with minimal
usage of tokens and can be reused. Conversely, the direct generation
of test inputs by the LLM would result in a token consumption that
increases proportionally with the quantity of test inputs generated.
3.3
Differential Testing
The third step of AID is constructing a test oracle through differen-
tial testing. Differential testing is a classical and powerful approach
employed to uncover semantic defects in programs [8]. Any in-
consistency between the programs’ behaviors (e.g., the output of
the program) based on the same situation (e.g., the same input)




Conference’24, April 2024, Washington, DC, USA
Algorithm 1 Diversity-first differential testing
INPUT: PUT, Set of program variants P, Set of generated inputs I
OUTPUT: Test cases
1: testCases ←∅
2: for input ∈I do
3:
diff ←∅
4:
output0 ←PUT (input)
5:
for P ∈P do
6:
output ←P(input)
7:
if output ≠output0 then
8:
Add output to diff
9:
end if
10:
end for
11:
if diff ≠∅then
12:
oracle ←most frequent element in diff
13:
test ←(input, oracle)
14:
Add test to testCases
15:
end if
16: end for
17: return 𝑡𝑒𝑠𝑡𝐶𝑎𝑠𝑒𝑠
indicates a potential bug. It can be used only when multiple imple-
mentations with the same intent exist. AID method enables us to
conduct differential testing based on a single PUT.
AID compares the outputs of different generated program vari-
ants when provided with the same generated test inputs, and any
discrepancy indicates a potential defect. The detailed algorithm is
shown in Algorithm 1. AID employs diversity-first differential
testing in this step. If any program variant 𝑃produces a𝑜𝑢𝑡𝑝𝑢𝑡that
is different from the output of PUT 𝑜𝑢𝑡𝑝𝑢𝑡0, we consider that we
identify a defect in PUT and take 𝑜𝑢𝑡𝑝𝑢𝑡as the test oracle. If multi-
ple program variants produce outputs different from the 𝑜𝑢𝑡𝑝𝑢𝑡0
with regard to the same input, AID will select the most frequent
output as the test oracle.
The diversity-first differential testing algorithm is counterintu-
itive as developers generally follow the majority voting principle
in differential testing. The insight behind this algorithm is that
although the program variants obtained in the program genera-
tion step rarely introduce new defects, they are likely to suffer the
same defect with PUT. Therefore, we place greater trust in program
variants that exhibit different behavior from the PUT.
4
