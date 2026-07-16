RELATED WORK
We summarize related work from three aspects.
Search-based test generation. First we introduce search-based
test generation methods [10, 20–22], which are popular traditional
testing methods. There are many automated testing tools developed
based on this method, such as EvoSuite [10] and Pynguin [20]. The
methods target improving code coverage without adequately con-
sidering defect identification. Such methods often remain entirely
unaware of program specifications throughout the entire search
process, making it highly unlikely for them to actively discover in-
consistencies between program behavior and specifications. These
tools are primarily used to generate test inputs, but can also gener-
ate test cases. However, these test cases use a regression oracle [4, 6],
(assuming the implementation of the PUT is correct), making it im-
possible to discover functional defects in the existing PUT. Fuzzers
like AFL [38] can also be considered as search-based methods. How-
ever, in most cases, a fuzzer can only identify defects based on
predefined oracles (such as crashes and efficiency issues) and is
unable to detect specific functional defects in the PUT.
Test oracle generation. Early methods used specification min-
ing [12, 27, 39] to complete test oracle generation, and their overall
performance was mediocre. More recently, the academic commu-
nity has shifted its focus toward using neural methods for ora-
cle generation [6, 28, 29, 32]. TOGA [6] is the latest state-of-the-art
method; however, TOGA’s precision is very low, at only 0.38%, which
is far from practical for real-world applications. Most of these meth-
ods are orthogonal to AID, as AID focuses on generating test inputs
and test oracles with the specifications. Moreover, AID’s precision
ranges from 69.3% to 85.1%, making it practically valuable.
LLMs for test generation. In recent years, the application of
LLMs in the field of software engineering has garnered significant
attention, with many studies focusing on using LLMs for test gen-
eration [9, 31]. We dedicate a separate subsection to summarize
these works.
Recently, there have been works related to LLMs for test genera-
tion such as ChatTester [37], TestPilot [25], ChatUnitTest [35],
and SymPrompt [24]. Among these, only ChatTester involves gen-
erating test oracles for finding defects, adopting a strategy similar
to Differential Prompting where it first summarizes the pro-
gram’s specification for test generation. The other works aim to
generate test prefixes to increase coverage. It is important to note
that although some works appear to generate test oracles, they
actually only produce regression oracles, such as TestPilot and
ChatUnitTest, because these methods use error messages from
existing PUT runtime to fix the generated test oracles. These works
are orthogonal to AID, as they do not consider the circumstances
involving existing specifications and test suites.
Differential Prompting [15] is the most relevant recent work,
and it is the state-of-the-art existing test generation method for
finding functional defects. This paper has already devoted consid-
erable content to comparing Differential Prompting (DPP) and
AID, so we do not elaborate further here.
6
