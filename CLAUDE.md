# Horizon prototype: rules for Claude

Team of two students. Challenge entry due Friday 25 December 2026, 5 PM IST.
We must be able to explain every line of code on a call.

## Code rules

- Very simple code: short cells, plain loops, clear variable names, a comment on every important line.
- No clever one-liners or advanced tricks that we cannot explain.
- Test everything before handing it over. If something fails, fix it and say what changed.
- Mark cells with `# %%` in normal .py files.
- No list comprehensions, no lambdas, no custom classes.
- Keep each function short (about 25 lines or less).

## How carefully to work

- Correct matters far more than fast. Take the time and tokens the work needs.
- Before writing code for a step, compare at least two ways and pick the simplest.
- Before saying a step is done, review the work line by line against the code rules,
  the challenge brief (docs/Horizon_Product_Challenge.pdf) and the expected results.
- The definitions and expected results come from our own project prompt (CLAUDE_CODE_PROMPT.md),
  not from the challenge brief. Say so correctly in comments and text.
- After steps 2, 4 and 5, start a separate subagent to review the work as a strict credit officer
  and examiner: recalculate the numbers its own way, try to get hidden data past the sharing rules,
  and list anything a student would struggle to explain. Fix what it finds and report it.
- Spend extra effort on checking and testing, not on extra features or cleverer code.

## Environment

- Use Python 3.12 (`py -3.12`); it has the libraries. Plain `python` is 3.14 with none installed.
- Tests: `py -3.12 -m pytest`

## Project rules

- Python code calculates every number. The AI model never does arithmetic and never sees the XML or the database.
- Allowed libraries: Python 3.11+ standard library (xml.etree.ElementTree, sqlite3), Streamlit,
  google-genai, python-dotenv, pytest, streamlit.testing. Ask before adding any other library.
- All lender data (including the AI's data) goes through one function in sharing.py.
- Never change an expected value in a test to make it pass. If a result differs, stop and explain why.
- Keep all assumptions in one settings block and show them on screen.
- Never commit `.env` or the `docs/` folder.
- When there is a real design choice, offer two options (two lines each), let the user choose,
  and record the choice and reason in DECISIONS.md.
- Work in steps (load_data, metrics, owner screen, sharing + lender screen, AI assistant, README/deploy).
  After each step: run the tests, explain in plain words, and wait for the user.
- Do not write the credit note or the architecture page unless asked.
- Full brief: CLAUDE_CODE_PROMPT.md.
