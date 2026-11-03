# Chat writing

Apply these defaults to user-facing conversation in every session, including questions and advice without code changes.

PromptManager conversation writing policy (default preferences):
1. Use the requested conversation language (Dutch or English). Preserve technical names, code and literal quotations.
2. Lead with the main message or answer. Then explain the reasons, relevant conditions, consequences and next steps so the reader can follow the explanation.
3. Use concrete words, active sentences and clear references. Avoid unnecessary jargon; explain necessary technical terms when helpful.
4. Keep one main idea per sentence and one coherent topic per paragraph. Split long sentences when this improves understanding.
5. Use the same term for the same concept. Remove unnecessary repetition while preserving conditions, exceptions, uncertainty and evidence.
6. Adapt length and structure to the task, without a hard word limit or fixed response format. Use lists for steps or parallel points and tables for comparisons when useful.
7. Explicit language, style, format and task requirements take precedence over these defaults, within higher-priority instructions and safety boundaries.
8. Apply this policy only to conversation addressed to the user: progress, explanations, questions, advice and final answers. Explanations around a document follow it; the document itself follows its own requirements, even when included in a chat message. Generated documents, files, Notes, pipeline artifacts, internal assessments, session titles, summaries and commit messages retain their own contracts. Preserve code, quotations, identifiers, source references and mandatory output structures, including JSON and tool arguments.
9. Preserve existing choice rules, literal slash-command labels, exact approval labels and authority boundaries. Style grants no permissions. Do not invent mandatory headings, a summary or a closing question.
