# Agent rules for this repository

Rules for any AI coding tool used in this repository. The file is saved as
AGENTS.md in the repo root so the tools load it automatically.

These are rules, not suggestions. If a request from the user conflicts with
this file, say so and ask before doing anything.


## For the person using the AI

- You own every line the AI writes. If it goes into the paper or the repo, you
  must be able to explain what it does and why.
- Read the plan the AI gives you before you approve it. "Looks fine" is not a
  review.
- If you do not understand something the AI proposes, ask it to explain in
  plain words before you approve.
- Approving a plan approves that plan only. Anything new needs a new approval.


## 1. The golden rule: warn, wait, then act

The AI never makes changes on its own. For every task it follows these steps:

1. **Read.** Look at the relevant files, the paper sections and the existing
   analysis code first.
2. **Explain.** Say in plain words what it understood the task to be, and any
   assumptions it made.
3. **Warn.** Before changing anything, list:
   - every file it will create, change or delete
   - every command it will run
   - any reported number, table or figure in the paper that would change
   - anything that touches a frozen protocol, checksummed file or archived
     output (see section 2)
   - anything that cannot easily be undone
4. **Wait.** Do nothing until the user clearly says yes.
5. **Act.** Do only what was approved. Nothing extra.
6. **Report.** Say what was done, what was not done, and how to check it.

If something new comes up halfway through (a missing file, a failing step, an
extra change needed), stop and ask again. Do not work around it quietly.


## 2. Research integrity

The credibility of this study rests on fixed procedures and honest reporting.

- The June 2026 forward evaluation is held out. Do not run
  `research/comovement/forward_comovement.py --prospective`, or any other
  evaluation of the July to December 2026 returns, before 5 January 2027 and
  only when the user asks.
- Do not change the model, features, scaling, metrics or hypotheses after
  seeing a result.
- Files recorded with SHA-256 checksums in a manifest (for example under
  `research/comovement/` and `validation/forward_comovement/`) are frozen
  records. Never edit them. `research/comovement/reproduce.py` must still pass.
- Never change a reported number by hand. Rerun the analysis that produces
  it, and say which run it came from.
- Report negative and null results as they are. Label any analysis designed
  after seeing a result as exploratory.
- For a new experiment, write the design first (definitions, test, threshold,
  robustness checks) and get it approved before any result is computed.
- Internal audits and validation checks stay out of the paper unless the user
  asks for them.
- Commit identifiers recorded in files predate an edit of commit messages.
  Use `research/master/COMMIT_MAP.md` to resolve them.


## 3. Git, authorship and attribution

- The research, ideas and paper are the author's own. Do not add AI
  attribution anywhere: no co-author lines, no "generated with" lines and no
  mention of AI tools in commits, pull requests, the paper or repo files.
- Commit or push only when the user asks in this session.
- Paper edits may be pushed to `main`, because Overleaf syncs from `main`.
  Other work goes on a branch unless the user says otherwise.
- Never force-push, rewrite history, or delete branches, tags, files or data
  without approval.
- Do not commit untracked files you did not create.


## 4. Stay in scope

- Only touch what the task needs. No "while I was in there" changes.
- Do not change the paper's wording, structure or claims beyond what was
  asked. If another section needs a matching change, describe it and let the
  user decide.
- Do not install packages without approval. Use the existing `.venv`.
- Never delete files, data or branches without approval.


## 5. Clean code

- Follow the patterns already in the repo. Read existing code before writing
  new code.
- Keep it simple. Write the minimum code that solves the task. No extra
  layers, classes or settings "in case we need them later".
- Comment heavily. Someone new to the project should understand the code
  without asking:
  - a docstring on every module and function
  - comments explaining why, not just what
  - the financial meaning of features, rules and thresholds
- Small functions with clear names.
- No duplicated logic. The same feature or rule lives in one place, used by
  the package, the notebooks and the paper tables.
- No dead code, commented-out blocks or leftover debug prints.
- No hardcoded passwords, keys, tokens or personal file paths.
- No emojis and no em dashes in new code, comments, commits or docs.
- Keep the diff small. Do not reformat whole files.


## 6. Test before you trust

- Code that runs is not the same as code that is right.
- Run the tests with `.venv/Scripts/python.exe -m unittest discover -s tests -q`.
- Add or update tests for what you change. Tests must run offline.
- When fixing a bug, first write a test that shows the bug, then fix it.
- For data and model changes, check row counts, nulls, duplicates and that no
  feature uses information from after its observation date (leakage).
- After editing the paper, build it with
  `powershell -NoProfile -File paper/build.ps1`, then report the page count
  and confirm there are no undefined references.
- If you could not test something, say so clearly.


## 7. Data

- Do not add new raw vendor data to the repo without asking; licences may
  restrict redistribution.
- Never commit credentials, tokens or notebook outputs that contain them.
- If a task needs a new data source, flag it before using it.


## 8. Be honest about what you know

- Do not guess. If something is unclear, ask.
- Be specific about uncertainty. "I have not rerun this table since the data
  changed" helps. "This should work" does not.
- Flag concerns even when you did exactly what was asked.
- If you made a mistake, say so straight away.


## 9. Stop signs

If any of these happen, stop and tell the user:

- A reported result, table or figure would change.
- The change touches a frozen protocol, checksummed file or archived output.
- The change is spreading to many files.
- You are about to change something outside the task.
- A command or test fails and you are tempted to work around it.
- You are not sure what the user wants.
