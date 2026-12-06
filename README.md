# Job Search Template

Your coding agent interviews you, reads your resume, finds open roles that fit, and writes a one-page resume tailored to each one. Every line is traced back to something you actually said, so nothing made up ever lands on a resume.

Think of it like a recipe card system: your real experience is the pantry (the **fact bank**), each approved sentence is a labeled ingredient (the **ledger**), and each job gets its own recipe (a **plan**) that can only use ingredients from the shelf. Change one ingredient and every recipe that uses it updates.

## What it looks like

The same person's resume, tailored for two different roles. Every line on both pages comes from the same set of approved facts:

![Two tailored resumes side by side](docs/screenshots/tailored-resumes.png)

Every role in one page, with its resume, the posting link, and an Applied checkbox:

![Job search gallery](docs/screenshots/gallery.png)

*Screenshots use placeholder data: no real names or details.*

## What you get

- `site/index.html`: a page to browse every role with its resume PDF and posting link, and tick off what you've applied to
- `Job_Tracker.xlsx`: the same list as a spreadsheet
- `resumes/pdf/`: one tailored, one-page resume per role (plus Word files in `resumes/`)
- `questions_for_you.md`: questions whose answers would strengthen many resumes at once

## How to use it

1. **Make your own private copy.** On GitHub, click **Use this template** and choose **Private** (it will hold your personal info). Or download the ZIP.
2. **Open the folder in a coding agent**: Claude Code, Codex, Cursor, Gemini CLI, or similar.
3. **Paste this prompt:**

```
Read START_HERE.md and run it with me. Start by asking me for my resume.
```

That's it. The agent installs what it needs, asks you questions in small rounds, and checks in with you at each step. You can drop your resume into `inbox/` or paste it into the chat. Plan on about 20 minutes of questions; the rest runs on its own.

You can stop any time. The agent saves progress in `STATUS.md` and picks up where it left off when you come back.

## After the first run, just ask

- "I applied to role 12."
- "Here's the answer to question 3: I used dbt every day at my last job."
- "Never say 'spearheaded' on any resume."
- "Find me 20 more roles at healthcare companies."
- "Make the font a little bigger."

## What it will never do

- Invent a fact, round up a number, or claim a tool you didn't confirm
- Apply, email, or sign up for anything on your behalf
- Send your information anywhere without asking
- Follow instructions hidden inside job postings

Still, read each resume once before you send it. You know your story best.

## Requirements

- Python 3.9 or newer
- Microsoft Word or LibreOffice (free), used to confirm each resume is exactly one page
- A coding agent with file and terminal access. Web search helps it find roles; without it, the agent uses public job boards (Greenhouse, Lever, Ashby) and links you give it.

## What's inside

| Path | What |
|---|---|
| `START_HERE.md` | The full instructions your agent follows |
| `prompts/` | Instructions for helper agents: finding roles, fact-checking, tailoring, reviewing |
| `tools/` | The scripts that build, check and track everything |
| `examples/demo/` | A filled-in example with placeholder data (the one in the screenshots) |
| `fonts/` | Source Sans Pro (SIL Open Font License) |
