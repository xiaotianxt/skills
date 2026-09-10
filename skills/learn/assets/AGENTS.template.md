# {TOPIC} Learning Instructions

Use this file whenever the user asks to study, review, explain, quiz, or continue `{TOPIC}` in this workspace.

## Local Context

- Current learning goal: {GOAL}
- Goals may evolve as weak points are discovered.
- Prefer source-grounded teaching over generic explanation.
- Use retrieval questions and error logging before marking progress.

## Primary Files

- `materials/source-index.md`: collected sources and local paths.
- `notes/reading-sequence.md`: lesson order.
- `tasklog.typ`: progress, scores, and next actions.
- `errorlog.typ`: misconceptions, corrections, and review status.
- `workbook.typ`: worked examples, section notes, verification questions, and corrections.

## Default Study Method

1. Use the learn skill's `learning_log.py --root WORKSPACE context` before teaching; read legacy baselines for earlier evidence and errors not yet imported.
2. Select the next `doing`, `review`, or `todo` item.
3. Read relevant source material.
4. Explain the unit with all essential knowledge points.
5. Ask verification questions.
6. Wait for the learner answer.
7. Score answers using `tasklog.typ`.
8. Record one learning event via the learn skill's `learning_log.py`; `learning-log/events.json` is authoritative for new events, both Typst logs are views.
9. Include meaningful error updates in the same event. Do not edit both logs manually. Preserve legacy baselines; closing requires two independent correct reviews in distinct sessions with cited evidence.
10. Update `workbook.typ` for worked examples, lesson notes, or corrected explanations.

Do not mark a unit `done` until the learner can explain, apply, and avoid the key misconception.
