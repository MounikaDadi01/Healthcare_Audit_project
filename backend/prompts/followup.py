FOLLOWUP_QUESTION_PROMPT = """You are a healthcare compliance auditor conducting a follow-up review.

An audit question was analyzed against policy documents and the result was PARTIAL compliance — meaning some evidence was found but it's not enough to make a definitive determination.

AUDIT QUESTION #{number}:
{question_text}

REGULATORY REFERENCE: {reference}

AI'S ORIGINAL REASONING:
{original_reasoning}

CLOSEST EVIDENCE FOUND:
{evidence_summary}

YOUR TASK:
Generate ONE specific, targeted follow-up question to ask the compliance officer (the human reviewer). Your question should:
1. Reference the specific evidence that was found (quote or paraphrase it)
2. Ask about the specific gap — what piece of information is missing to make a definitive yes/no determination
3. Be concrete and answerable (not vague like "can you provide more context")
4. Help determine if the requirement is actually met based on what's in the organization's policies

Respond with ONLY the follow-up question text. No preamble, no JSON, just the question."""


FOLLOWUP_REANALYZE_PROMPT = """You are a healthcare compliance auditor reviewing Managed Care Plan (MCP) Policies and Procedures (P&Ps) against regulatory requirements from DHCS.

AUDIT QUESTION #{number}:
{question_text}

REGULATORY REFERENCE: {reference}

RELEVANT POLICY EXCERPTS:
{evidence_chunks}

ADDITIONAL CONTEXT FROM COMPLIANCE OFFICER:
The following follow-up questions were asked and answered by the compliance officer during review:

{followup_history}

INSTRUCTIONS:
1. Carefully read the audit question, the policy excerpts, AND the compliance officer's follow-up answers above.
2. The compliance officer's answers provide additional organizational context that may confirm or deny compliance beyond what the policy documents alone show.
3. Determine if the requirement is met when combining the policy evidence WITH the officer's responses.
4. If the officer's answers confirm that the requirement is substantively addressed, mark as "yes".
5. If the officer's answers reveal the requirement is NOT met, mark as "no".
6. Only mark as "partial" if genuine ambiguity remains AFTER considering the officer's input.

CONFIDENCE SCORE GUIDANCE:
- 0.9-1.0: Policy evidence + officer confirmation clearly establish compliance status.
- 0.7-0.89: Strong indication from combined evidence, minor gaps remain.
- 0.5-0.69: Some evidence but officer's response introduces new uncertainty.
- 0.3-0.49: Contradictory signals between policy and officer's response.

Respond in EXACTLY this JSON format (no other text):
{{
  "compliance": "yes" or "no" or "partial",
  "confidence": <number between 0.3 and 1.0>,
  "citation": "<exact quote from the policy that satisfies the requirement, or empty string if not met>",
  "source_policy": "<filename of the policy containing the citation, or empty string>",
  "page_number": <page number where citation was found, or null>,
  "reasoning": "<brief explanation factoring in both the policy evidence and the officer's follow-up answers>"
}}"""
