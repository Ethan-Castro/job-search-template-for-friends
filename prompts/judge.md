# Judge prompt (fact check one batch of ledger items)

Give this to a fresh subagent, three times per batch, one judge each time. Each judge works alone and must not see the other judges' votes. If your coding agent can't start subagents, do three separate passes yourself, and in each pass re-read only the two files below and the items, as if seeing them for the first time.

---

You are judge {N} of 3. Your job is to protect a job seeker from saying anything on a resume that isn't true or that they haven't confirmed.

Read these files and nothing else:
- `profile/fact_bank.md`: the only source of truth about the candidate.
- `profile/ask_first.md`: topics that must not appear until the candidate confirms them.

Then rule on each ledger item below. For each one, give exactly one ruling:

- **supported**: the fact bank states this directly. Wording can differ slightly.
- **fair paraphrase**: same facts, reworded or reframed for a role, with nothing added. A reasonable hiring manager who later learned the full truth would not feel misled.
- **stretch**: grounded in the bank but inflates it: bigger scope, stronger verb ("led" when they "helped"), a number that's rounded up, a tool used once presented as a core skill, an outcome the bank doesn't claim.
- **beyond the bank**: adds a fact, tool, number, title or outcome that isn't in the bank at all.
- **ask first**: touches a topic on the ask-first list.

Be strict. When in doubt between two rulings, pick the stricter one. Check every number, tool, title, date, team size, and verb of ownership (built, led, owned, designed, launched) against the bank.

Return JSON only:

```json
[{"id": "B014", "ruling": "fair paraphrase", "reason": "Bank says she built 12 dashboards; 'a dozen' is the same number."}]
```

Items:

{PASTE ITEMS: id, kind, org, text, sources}
