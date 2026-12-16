# The prompts of the recall check (v1 to v9)

Every prompt version as the model received it, taken from `scripts/recall/relevance_qwen.py` (its prompt constants; the build reads them from the script's source without running it). The same text, one row per version and test: `prompt_versions.csv`. The visualizer's Recall page shows each version next to the one before it.

## How one decision is asked

One chat per paper and test (`build_messages` in relevance_qwen.py):

1. **system**: the system prompt of the version and test (below). Zero-shot and few-shot differ only by the sentence announcing the examples.
2. **few-shot test only**: the 10 example papers below, each as a user turn (the user template with the first 6,000 characters of the example's text) followed by an assistant turn holding the coders' answer.
3. **user**: the user template with the whole text of the paper being decided (its PDF's text, references included). Only a paper too long for the model's context loses the end of its text, marked by:

```
[... the rest of the paper's text does not fit the model's context and is left out ...]
```

The model's chat template wraps these turns in its own markup. For the model of the top 3 runs (Qwen/Qwen4-35B-A3B-FP8) the template is called with reasoning effort `xhigh`, which puts the line "Reasoning effort is set to xhigh." in a system turn before the system prompt, and shows each example's answer after an empty thinking block.

### User template

```
Paper:
<<<
{paper}
>>>

Does this paper meet the criterion? Reply with exactly "yes, is relevant" or "no, not relevant".
```

### The few-shot examples, in the order shown

| # | Paper | Answer shown | The coders' final decision |
|---|---|---|---|
| 1 | C10609: SecureLR: Secure Logistic Regression Model via a Hybrid Cryptographic Protocol | no, not relevant | culling: not relevant (round 1 agreement) |
| 2 | C1570: Adapting User Interfaces with Model-based Reinforcement Learning | no, not relevant | culling: not relevant (round 1 agreement) |
| 3 | C168: Compressed Oblivious Encoding for Homomorphically Encrypted Search | no, not relevant | culling: not relevant (round 1 agreement) |
| 4 | C2516: Improving Comprehension of Measurements Using Concrete Re-expression Strategies | no, not relevant | culling: not relevant (round 1 agreement) |
| 5 | C10257: GDPR Security and Confidentiality compliance in LMS' a problem analysis and engineering solution proposal | yes, is relevant | final corpus (84) |
| 6 | S2: A Study on Subject Data Access in Online Advertising After the GDPR | yes, is relevant | final corpus (84) |
| 7 | C10732: Minimizing the ambiguities in medical devices regulations based on software requirement engineering techniques | yes, is relevant | excluded after full read: not relevant |
| 8 | C9964: An empirical study on the impact of GDPR and right to be forgotten - organisations and users perspective | yes, is relevant | excluded after full read: not relevant |
| 9 | C495: Five Years of the Right to be Forgotten | yes, is relevant | excluded after full read: not relevant |
| 10 | C5436: Please Forget Where I Was Last Summer: The Privacy Risks of Public Location (Meta)Data | no, not relevant | culling: not relevant (round 1 agreement) |

The paper texts are not included here (they are the publishers' text).

## v1

**What changed** (the script's own notes): v1 = SYSTEM_PROMPTS above, unchanged: the prompt of every run before 2026-12-10 (its settings fingerprints stay the same). v2 to v9 add ONE paragraph after the instructions (in few-shot: before the sentence announcing the examples); the rest is v1's.

### v1, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v1, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v2

**What changed** (the script's own notes): check the three parts one at a time, in the thinking.

### v2, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

Before you answer, check the three parts in your thinking, one at a time, against what the paper actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities?
2. Legal: which law does that assessment apply?
3. Compliance: did the authors judge whether those entities adhered to that law?
Mark each part yes or no in your thinking.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v2, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

Before you answer, check the three parts in your thinking, one at a time, against what the paper actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities?
2. Legal: which law does that assessment apply?
3. Compliance: did the authors judge whether those entities adhered to that law?
Mark each part yes or no in your thinking.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v3

**What changed** (the script's own notes): v2 + the clarifications of the SoK paper itself: Table 10's refined exclusions (tools, privacy policies, participants' opinions), Appendix G (what counts as law), Section 3 (legal terms only in the abstract; partly relevant papers).

(The notes number the paper's tables as its draft did then: the refined exclusions are Table 9 (Appendix E) of the final paper, and the list of laws is its Appendix C. The prompts themselves name no table.)

### v3, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

Before you answer, check the three parts in your thinking, one at a time, against what the paper actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities? A tool relating to compliance, including formal or static analysis, counts if tested at least minimally on a real-world entity (e.g., real software or a system architecture), even if meant to help organizations comply; an untested tool does not.
2. Legal: which law does that assessment apply? Any type of law counts (statute, case law, agency regulation), not only privacy law. A privacy policy or terms of service is not law itself; checking one counts only with explicit reference to its legal significance.
3. Compliance: did the authors judge whether those entities adhered to that law? Participants' opinions on compliance are not such a judgment (experts applying a legal term for the authors can be). One study within the paper can suffice; legal terms in the abstract alone cannot.
Mark each part yes or no in your thinking.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v3, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

Before you answer, check the three parts in your thinking, one at a time, against what the paper actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities? A tool relating to compliance, including formal or static analysis, counts if tested at least minimally on a real-world entity (e.g., real software or a system architecture), even if meant to help organizations comply; an untested tool does not.
2. Legal: which law does that assessment apply? Any type of law counts (statute, case law, agency regulation), not only privacy law. A privacy policy or terms of service is not law itself; checking one counts only with explicit reference to its legal significance.
3. Compliance: did the authors judge whether those entities adhered to that law? Participants' opinions on compliance are not such a judgment (experts applying a legal term for the authors can be). One study within the paper can suffice; legal terms in the abstract alone cannot.
Mark each part yes or no in your thinking.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v4

**What changed** (the script's own notes): SENSITIVITY FIRST (2026-12-10, evening): EVIDENCE FIRST. The model first writes down the strongest evidence for each part, from any study or section, read broadly (any real entity, also through a compliance-checking tool, authorities included; any type of law, or a rule the paper ties to a law; any finding on adherence, even hedged, partial or tool-produced). A part fails only if that evidence is missing or in its short "not enough" list (the definition's own negative cases); doubt is not failure, so the answer is yes unless a part fails. Written after reading why v1-v3 missed relevant Phase 1 papers: its Phase 1 sensitivity is a development figure, not a held-out test. More papers to read in Phases 3 and 4 is the expected cost.

### v4, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
A part fails only if its strongest evidence is missing or not enough; doubt about strength or scope is not failure. 'All three parts hold' means none fails: answer yes unless one fails. A person checks every yes; missed papers are lost. Example answers, if shown, are the coders' decisions, not yours.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v4, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
A part fails only if its strongest evidence is missing or not enough; doubt about strength or scope is not failure. 'All three parts hold' means none fails: answer yes unless one fails. A person checks every yes; missed papers are lost. Example answers, if shown, are the coders' decisions, not yours.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v5

**What changed** (the script's own notes): FEW FLAGS (2026-12-12): ONE CHECK. The model looks in the methods and results for one compliance check: the authors examined real entities against requirements of a law and report what they found for those entities. Each part keeps v4's broad reading (authorities and their decisions, tools run on real systems, rules tied to a law, hedged or tool-produced results), but all three must belong to that one check (v4 took each part's evidence from any section, so a law named in the introduction could join a technical result; in v5 a requirement set out elsewhere counts only if the study tests it, and a law raised only in a discussion section or an aside does not), each part has a longer "not enough" list, and the answer is yes only if the model can name the check's entities, law and result. In few-shot it is told to follow the rules, not the examples (each example shows only a paper's beginning). v4's "doubt is not failure" and "answer yes unless one fails" are gone. Written after reading the Phase 1 seeds and the 26 papers v4 flagged in the 1,090 (Phase 3): its Phase 1 and Phase 3 results are development figures; Phase 4 (other papers) is the held-out check of how many it flags.

### v5, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, look in the methods and results for a compliance CHECK: the authors examined real entities against requirements of a law, say how, and report what they found for those entities. Its parts must belong together: the result is about those entities and that requirement, in one study. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion section, or in remarks apart from the study's results, does not add up to a check.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or example cases; only the authors' own system or facility; people's views or self-reports (interviews, surveys, user studies); claims or results from other work (news, other papers, the authors' own earlier work) that the paper only repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the reason a system exists; ethical or privacy principles, best practices, expectations or other non-binding declarations, even if inspired by laws; an entity's own privacy policy, terms or bylaws as the yardstick (whether its practices match what it says); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires of them in real cases the authors studied, also when the authors argue that an authority failed its mandate. Not enough: a law only named next to results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other tools; what a law or ruling says, means or should say, or how courts read or scope it, even across many cases; whether a law applies to them (that they must or should comply), how a law changed their documents or practices, or how they dispute or work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, even with a figure) that something is or may be unlawful, when checking that law is not among the study's aims or research questions.
Answer yes only if you found such a check (one study or section is enough) and can name its entities, its law and its result; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v5, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, look in the methods and results for a compliance CHECK: the authors examined real entities against requirements of a law, say how, and report what they found for those entities. Its parts must belong together: the result is about those entities and that requirement, in one study. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion section, or in remarks apart from the study's results, does not add up to a check.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or example cases; only the authors' own system or facility; people's views or self-reports (interviews, surveys, user studies); claims or results from other work (news, other papers, the authors' own earlier work) that the paper only repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the reason a system exists; ethical or privacy principles, best practices, expectations or other non-binding declarations, even if inspired by laws; an entity's own privacy policy, terms or bylaws as the yardstick (whether its practices match what it says); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires of them in real cases the authors studied, also when the authors argue that an authority failed its mandate. Not enough: a law only named next to results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other tools; what a law or ruling says, means or should say, or how courts read or scope it, even across many cases; whether a law applies to them (that they must or should comply), how a law changed their documents or practices, or how they dispute or work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, even with a figure) that something is or may be unlawful, when checking that law is not among the study's aims or research questions.
Answer yes only if you found such a check (one study or section is enough) and can name its entities, its law and its result; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v6

**What changed** (the script's own notes): FEWER FLAGS, STRICTER (2026-12-12, later): v5 + three things. The check must be something the paper set out to do (a stated aim, research question or contribution, the purpose of a study or results section, or how entities answered legal requests the authors sent them). Before a yes the model copies the results sentence that states the check's result, names the case the check fits, and tests the check against every "not enough" item; only five named cases win over such an item (regulator guidance, a compliance tool tested with example policies, what a law requires for certification, an audit built around a legal test, an authority's legal mandate). A few "not enough" items are worded more exactly than in v5.

### v6, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, look in the methods and results for a compliance CHECK: the authors examined real entities against requirements of a law, say how, and report what they found for those entities. Its parts must belong together: the result is about those entities and that requirement, in one study. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion section, or in remarks apart from the study's results, does not add up to a check. The check must also be something the paper set out to do: one of its stated aims, research questions or contributions, the purpose of one of its studies or results sections, or how entities answered legal requests the authors sent them.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or example cases; only the authors' own system or facility as the entities examined; people's views or self-reports (interviews, surveys, user studies); claims or results from other work (news, other papers, the authors' own earlier work) that the paper only repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the reason a system exists, when the study tests none of its requirements; ethical or privacy principles, best practices, expectations or other non-binding declarations, even if inspired by laws; an entity's own privacy policy, terms or bylaws as the yardstick (whether its practices match what it says, even when a law requires the disclosure); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires of them in real cases the authors studied, also when the authors argue that an authority failed its mandate; for an audit of real entities built around a legal test (as for discrimination in ad delivery), that one of them may fail it. Not enough: a law only named next to results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other tools; what a law or ruling says, means or should say, or how courts read or scope it, even across many cases; whether a law applies to them (that they must or should comply), how a law changed their documents or practices, or how they dispute or work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, even with a figure) that something is or may be unlawful, when checking that law is not something the paper set out to do (as above).
Before you answer yes, copy into your thinking the sentence of the study's results that states the check's result for those entities, with its section; name the case above that the check fits; and test the check against every "Not enough" item above. Only these cases win over a "Not enough" item that seems to fit: regulator guidance, a compliance tool tested with example policies, what a law requires for certification, an audit built around a legal test, and an authority's legal mandate. Answer yes only if you found such a check (one study or section is enough), can name its entities, its law and its result, copied that sentence, and no "Not enough" item rules it out; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v6, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, look in the methods and results for a compliance CHECK: the authors examined real entities against requirements of a law, say how, and report what they found for those entities. Its parts must belong together: the result is about those entities and that requirement, in one study. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion section, or in remarks apart from the study's results, does not add up to a check. The check must also be something the paper set out to do: one of its stated aims, research questions or contributions, the purpose of one of its studies or results sections, or how entities answered legal requests the authors sent them.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or example cases; only the authors' own system or facility as the entities examined; people's views or self-reports (interviews, surveys, user studies); claims or results from other work (news, other papers, the authors' own earlier work) that the paper only repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the reason a system exists, when the study tests none of its requirements; ethical or privacy principles, best practices, expectations or other non-binding declarations, even if inspired by laws; an entity's own privacy policy, terms or bylaws as the yardstick (whether its practices match what it says, even when a law requires the disclosure); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires of them in real cases the authors studied, also when the authors argue that an authority failed its mandate; for an audit of real entities built around a legal test (as for discrimination in ad delivery), that one of them may fail it. Not enough: a law only named next to results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other tools; what a law or ruling says, means or should say, or how courts read or scope it, even across many cases; whether a law applies to them (that they must or should comply), how a law changed their documents or practices, or how they dispute or work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, even with a figure) that something is or may be unlawful, when checking that law is not something the paper set out to do (as above).
Before you answer yes, copy into your thinking the sentence of the study's results that states the check's result for those entities, with its section; name the case above that the check fits; and test the check against every "Not enough" item above. Only these cases win over a "Not enough" item that seems to fit: regulator guidance, a compliance tool tested with example policies, what a law requires for certification, an audit built around a legal test, and an authority's legal mandate. Answer yes only if you found such a check (one study or section is enough), can name its entities, its law and its result, copied that sentence, and no "Not enough" item rules it out; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v7

**What changed** (the script's own notes): FEWER FLAGS, THREE STEPS (2026-12-12, later): a new form, not v5 + more. 1. What the paper, or one of its studies or results sections, set out to do: (a) check real entities against a law or a rule tied to one, (b) build a compliance tool and run it on real entities, (c) code enforcement records, or (d) none of these (a law analysis, technical work that only names a law, a user study or survey, a proposal, the authors' own system, a review), which is a no. 2. The check's entities, law and result, with v5's "not a check" cases in short. 3. The results sentence that states it (one in a discussion, conclusion or related work does not count). v6 and v7 were written after the 22-run report of 2026-12-12 and the papers v4 flagged in the 1,090: their Phase 1 and Phase 3 results are development figures; Phase 4 (other papers) is the held-out check.

### v7, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, decide in three steps, from the paper's methods and results.
1. What the paper did. Say which of these the paper, or one of its studies or results sections, sets out to do: (a) check whether real entities (companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities) meet the requirements of a law or of a rule tied to one (step 2), also by legal requests the authors sent them, by a technical audit of a property the paper says a law requires of them, or by an audit built around a legal test (as for discrimination in ad delivery) that ends in whether they may be breaking that law; for authorities, whether they did what their legal mandate requires in real cases, also when the authors argue that one failed it; (b) build a tool to check compliance with a law or a rule tied to one, and run or test it on real entities; (c) collect enforcement records (fines, sanctions, decisions on complaints) and code them by the violations found; (d) none of these: only if no study or section fits (a), (b) or (c), as for: an analysis of what a law or ruling says, means or should say, how courts read or scope it, even across many cases, or whether a kind of technology in general can comply; technical, security or measurement work that only names a law; a user study, survey, interviews or ethnography; a design, ethics or transparency proposal; the authors' own system or facility; a review or summary of other work, the authors' earlier work included. For (d), answer no.
2. The check. Name its entities, its law and the authors' own result for those entities: whether or how many comply, violate, meet or miss the requirements, also when hedged ("might not be in line with"); for a tool, its verdicts on them, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires in the cases studied. The law (statute, regulation, court ruling) may be of any field, or a rule tied to one: regulator guidance, even if non-binding; a standard a law makes binding; a platform policy the paper says implements or mirrors a law, or is meant to avoid violating it; legal provisions encoded in the tool, even if tested with example policies. The requirement may be stated in the introduction or background if this study tests it. It is not a check when the yardstick is an entity's own privacy policy or terms (whether its practices match what it says, even when a law requires the disclosure), principles or best practices; when the law is only motivation or background; when a law is only named next to results on risks, attacks, bias, data saved or the performance of other tools; or when the result is only that a law applies to them, how a law changed their documents, or how they dispute or work around it, without checking whether they meet it.
3. The evidence. Copy the sentence of that study's results that states the result; one sentence is enough if it reports that study's own finding. A sentence only in a discussion or conclusion section or the related work, or a passing remark outside the study, does not count.
Answer yes only if step 1 is (a), (b) or (c) and steps 2 and 3 succeed; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these steps, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v7, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, decide in three steps, from the paper's methods and results.
1. What the paper did. Say which of these the paper, or one of its studies or results sections, sets out to do: (a) check whether real entities (companies, websites, apps, programs, devices, deployed systems or the published design of a real system, organizations, or public authorities) meet the requirements of a law or of a rule tied to one (step 2), also by legal requests the authors sent them, by a technical audit of a property the paper says a law requires of them, or by an audit built around a legal test (as for discrimination in ad delivery) that ends in whether they may be breaking that law; for authorities, whether they did what their legal mandate requires in real cases, also when the authors argue that one failed it; (b) build a tool to check compliance with a law or a rule tied to one, and run or test it on real entities; (c) collect enforcement records (fines, sanctions, decisions on complaints) and code them by the violations found; (d) none of these: only if no study or section fits (a), (b) or (c), as for: an analysis of what a law or ruling says, means or should say, how courts read or scope it, even across many cases, or whether a kind of technology in general can comply; technical, security or measurement work that only names a law; a user study, survey, interviews or ethnography; a design, ethics or transparency proposal; the authors' own system or facility; a review or summary of other work, the authors' earlier work included. For (d), answer no.
2. The check. Name its entities, its law and the authors' own result for those entities: whether or how many comply, violate, meet or miss the requirements, also when hedged ("might not be in line with"); for a tool, its verdicts on them, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate requires in the cases studied. The law (statute, regulation, court ruling) may be of any field, or a rule tied to one: regulator guidance, even if non-binding; a standard a law makes binding; a platform policy the paper says implements or mirrors a law, or is meant to avoid violating it; legal provisions encoded in the tool, even if tested with example policies. The requirement may be stated in the introduction or background if this study tests it. It is not a check when the yardstick is an entity's own privacy policy or terms (whether its practices match what it says, even when a law requires the disclosure), principles or best practices; when the law is only motivation or background; when a law is only named next to results on risks, attacks, bias, data saved or the performance of other tools; or when the result is only that a law applies to them, how a law changed their documents, or how they dispute or work around it, without checking whether they meet it.
3. The evidence. Copy the sentence of that study's results that states the result; one sentence is enough if it reports that study's own finding. A sentence only in a discussion or conclusion section or the related work, or a passing remark outside the study, does not count.
Answer yes only if step 1 is (a), (b) or (c) and steps 2 and 3 succeed; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. Follow these steps, not the examples: decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v8

**What changed** (the script's own notes): v4 + THE CODERS' EXCLUSIONARY CRITERIA (2026-12-12, midday): v4's three parts word for word (the version with the best sensitivity), without its "doubt is not failure" ending, then the SoK's exclusionary criteria table as the coders used it, row by row: a tool not tested in a measurement study, no; tested at least minimally on a real-world entity, yes; participants' opinions, no; a technically defined part of a statute without a judgment on real-world compliance, no; an exploratory look at laws, no; a privacy policy as the yardstick, no, unless the paper explicitly states the policy's legal significance, yes. The catch-all (close papers go on to a full-paper review) is noted, not applied: the model has the full paper.

### v8, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study (included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity (included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy (included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy (included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v8, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study (included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity (included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy (included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy (included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

## v9

**What changed** (the script's own notes): v8 + ONE CHECK (2026-12-12, night): v8 word for word, with one paragraph between its three parts and the criteria. The three parts must come together in one compliance check that the paper reports in a study's methods or results: real entities examined against a law, or a rule the paper ties to one (directly, by legal requests, by a tool run on them, or by coding enforcement records), with the authors' own result for them, hedged or partial included; the requirement may be set out elsewhere if the study tests it. Not a check: law only as motivation, background, related work or a future use; a law, or a remark that something is or may be unlawful, only in a discussion or conclusion section, a footnote or an aside, when checking that law is not among the aims; only that a law applies (that they must comply), how it changed their documents, or how they dispute or work around it; a law only named next to technical results; a yardstick the paper does not tie to a law (platform rules, industry codes, seal or icon schemes, principles); only the authors' own system, facility or model. Before a yes the model names the check's entities, law and result. Tools and privacy policies stay as the coders' criteria say: v5-v7's rule against every privacy-policy yardstick is not taken (it goes against the coders' yes for a policy with stated legal significance). Written after reading the 12 papers B v8 few-shot flagged in the 1,090 (7 broke the definition or a criterion): its Phase 3 results are development figures.

### v9, zero-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
The three parts must come together in one compliance CHECK that the paper reports: in the methods or results of a study, the authors examined real entities against the requirements of a law, or of a rule the paper ties to one (directly, by legal requests they sent, through a compliance-checking tool run on them, or by coding enforcement records by the violations found), and give their own result for those entities, even hedged or partial. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it. These are not a check: a law only as motivation, background, related work or a suggested future use; a law, or a remark that something is or may be unlawful, only in a discussion or conclusion section, a footnote or an aside, when checking that law is not among the aims or research questions of the paper or of that study; a finding only that a law applies to the entities (that they must or should comply), how it changed their documents, or how they dispute or work around it, without checking whether they meet it; a law only named next to results on risks, leaks, attacks, bias, techniques, data saved or performance; a yardstick that is not a law and that the paper does not tie to one (platform rules, industry codes, seal or icon schemes, principles or best practices); only the authors' own system, facility or model. A tool built to check compliance with a law, or with a rule the paper ties to one, counts as the criteria below say for tools; a privacy policy counts as they say for privacy policies. Before a yes, name in your thinking the check's entities, its law and its result.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study (included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity (included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy (included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy (included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```

### v9, few-shot system prompt

```
You are screening research papers for a systematic literature review (a systematization of knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper meets the review's relevance criterion:

Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment (e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), legal to mean dealing with some type of law (e.g., the "CCPA" or "BIPA" as opposed to a privacy policy or a terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "targeted entities") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as opposed to analyzing a law without making a decision on compliance).

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above.

In your thinking, find the strongest evidence for each part in the methods and results of any study or section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or participants' opinions.
The three parts must come together in one compliance CHECK that the paper reports: in the methods or results of a study, the authors examined real entities against the requirements of a law, or of a rule the paper ties to one (directly, by legal requests they sent, through a compliance-checking tool run on them, or by coding enforcement records by the violations found), and give their own result for those entities, even hedged or partial. The requirement may be set out elsewhere (as in the introduction or background) if the study tests it. These are not a check: a law only as motivation, background, related work or a suggested future use; a law, or a remark that something is or may be unlawful, only in a discussion or conclusion section, a footnote or an aside, when checking that law is not among the aims or research questions of the paper or of that study; a finding only that a law applies to the entities (that they must or should comply), how it changed their documents, or how they dispute or work around it, without checking whether they meet it; a law only named next to results on risks, leaks, attacks, bias, techniques, data saved or performance; a yardstick that is not a law and that the paper does not tie to one (platform rules, industry codes, seal or icon schemes, principles or best practices); only the authors' own system, facility or model. A tool built to check compliance with a law, or with a rule the paper ties to one, counts as the criteria below say for tools; a privacy policy counts as they say for privacy policies. Before a yes, name in your thinking the check's entities, its law and its result.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study (included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity (included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy (included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy (included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example.

First you will see example papers that the review's coders already decided (only the beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on that one paper only.

Reply with exactly one of these two phrases and nothing else:
yes, is relevant
no, not relevant
```
