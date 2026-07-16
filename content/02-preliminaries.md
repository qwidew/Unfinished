PRELIMINARIES
In this section, we formally define the problem of defect-finding
test case generation and create a category for test cases.
2.1
Problem Definition
Here we present a formal definition of the problem of generating
defect-identifying test cases for plausible programs. Given a pro-
gram specification 𝑆, it corresponds to a mapping 𝑓from the input
space 𝐼to the output space 𝑂. Given any input 𝑖𝑛∈𝐼, the output
(test oracle) of a correctly implemented program is 𝑜𝑢𝑡= 𝑓(𝑖𝑛).
For a program under test (PUT) intended to implement this spec-
ification, the task of defect-identifying test case generation is to
discover a trigger input 𝑖𝑛𝑡along with its corresponding test ora-
cle 𝑓(𝑖𝑛𝑡), forming the pair (𝑖𝑛𝑡, 𝑓(𝑖𝑛𝑡)), such that the program’s
output 𝑃𝑈𝑇(𝑖𝑛𝑡) ≠𝑓(𝑖𝑛𝑡).
1https://anonymous.4open.science/r/AID/




Conference’24, April 2024, Washington, DC, USA
Specification
PROBLEM DESCRIPTION:
Give three numbers A, B and C, determine whether (A,B,C) is a permutation
of (5,7,5).
INPUT CONSTRAINTS:
1≤A,B,C≤10
Existing Test Suite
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
L.sort() 
numbers = [5,5,7] 
print('YES' if L==numbers else 'NO')
Correct Program
L = list(map(int,input().split())) 
print('YES' if L.sum()==17 else 'NO')
Defect-identifying
Test Case
INPUT
OUTPUT
5 4 8
No
PASS
PASS
PASS
Buggy plausible Program
FAIL
Figure 1: A motivating example.
In particular, if there exists a set of test cases known as the
existing test suite 𝑇0, where 𝑇0 is composed of multiple input and
output pairs (𝑖𝑛𝑗,𝑜𝑢𝑡𝑗), and if there is a program 𝑃0 that passes
all the test cases in this test suite 𝑇0 (i.e., ∀𝑗, 𝑃0(𝑖𝑛𝑗) = 𝑜𝑢𝑡𝑗), 𝑃0
is referred to as a plausibly correct program (a.k.a. plausible
program) relative to 𝑇0. Finding defects within such a plausible
program 𝑃0 is often a more challenging task because they are non-
trivial and tricky, most of which being logic corner cases [13, 18,
26, 36].
Two points need to be noted in our definition. First, specifications
often exist in the form of natural language in practical software
development, and the corresponding mapping 𝑓is often hard to
define explicitly. Second, the definition is relatively simplified, fo-
cusing solely on the program’s functional behavior, i.e., its output
under specified conditions, while overlooking non-functional be-
havior such as runtime efficiency and memory consumption. This
simplification effectively emphasizes the functional correctness of
the program, which is precisely the problem targeted in this paper.
Figure 1 shows an example. The specification requires a program
that determines if the array formed by the three input integers is
a permutation of (5,5,7). The logic of the first program is correct:
directly sorting the array and then comparing it with (5,5,7). How-
ever, the logic of the second program is flawed. This program only
checks if the sum of the three inputs equals 17, which is a necessary
but not sufficient condition. Unfortunately, the logical error in the
second program cannot be detected by the existing test suite. The
second program passes all the test cases of the existing test suite
but is still buggy, so we call it a buggy plausible program. The
goal of our test generation method is to generate a test case that
identifies the defects of such programs. As shown in the example
in the bottom-left corner of the figure, such a defect-identifying
test case must first be valid, meaning the test input is legal, the
test oracle is correct, so any correct program should pass this test
case. Secondly, this test case should cause the buggy program to
fail, thereby successfully identifying the defect within the program.
2.2
Category of Test Cases
Based on the problem definition, we define a category of test cases:
❶Test cases that correctly identify a defect (𝑻𝒄). For any
𝑡= (𝑖𝑛,𝑜𝑢𝑡) ∈𝑇𝑐, we have 𝑓(𝑖𝑛) = 𝑜𝑢𝑡and 𝑃𝑈𝑇(𝑖𝑛) ≠𝑜𝑢𝑡. This is
exactly the test case we want, which effectively identifies a defect
in PUT.
❷Test cases with right test oracles but do not identify any
defect (𝑻𝒓). For any 𝑡= (𝑖𝑛,𝑜𝑢𝑡) ∈𝑇𝑟, we have 𝑓(𝑖𝑛) = 𝑜𝑢𝑡and
𝑃𝑈𝑇(𝑖𝑛) = 𝑜𝑢𝑡. Test cases of this kind are trivial, neither positively
nor negatively significant for defect identification.
❸Test cases with wrong test oracles (𝑻𝒘). For any 𝑡=
(𝑖𝑛,𝑜𝑢𝑡) ∈𝑇𝑤, we have 𝑓(𝑖𝑛) ≠𝑜𝑢𝑡. These test cases are erro-
neous. They may lead to false negative, where 𝑃𝑈𝑇(𝑖𝑛) = 𝑜𝑢𝑡
but 𝑃𝑈𝑇(𝑖𝑛) ≠𝑓(𝑖𝑛). They may also lead to false positive, where
𝑃𝑈𝑇(𝑖𝑛) ≠𝑜𝑢𝑡but 𝑃𝑈𝑇(𝑖𝑛) = 𝑓(𝑖𝑛). False positives are more detri-
mental than false negatives because false positives can undermine
the credibility and practicality of the entire method.
❹Test cases with illegal input (𝑻𝒊𝒍𝒍). For any 𝑡= (𝑖𝑛,𝑜𝑢𝑡) ∈
𝑇𝑖𝑙𝑙, we have 𝑖𝑛∉input space 𝐼. These test cases are erroneous.
For any illegal test input, no test oracle exists, and all program
behaviors are undefined. These test cases might also lead to false
positives.
Any test case should fall into one of the above four categories.
Here, we have not taken into account other program behaviors
outside of program output, such as timeouts or crashes, because
we focus on identifying the functional defects within plausible
programs, and other behaviors fall outside the scope of this work.
For convenience, we define two additional types of test cases: We
define passed test cases (𝑻𝒑). For any 𝑡= (𝑖𝑛,𝑜𝑢𝑡) ∈𝑇𝑝, we have
𝑃𝑈𝑇(𝑖𝑛) = 𝑜𝑢𝑡. A passed test case 𝑡could belong to 𝑇𝑟, 𝑇𝑤, or 𝑇𝑖𝑙𝑙.
Then we define failed test cases (𝑻𝒇). For any 𝑡= (𝑖𝑛,𝑜𝑢𝑡) ∈𝑇𝑓,
we have 𝑃𝑈𝑇(𝑖𝑛) ≠𝑜𝑢𝑡. A failed test case 𝑡could belong to 𝑇𝑐, 𝑇𝑤,
or 𝑇𝑖𝑙𝑙.
3
