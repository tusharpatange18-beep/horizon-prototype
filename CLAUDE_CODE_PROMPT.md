# Project: Horizon prototype

We are a team of two students building a challenge entry, due Friday 25 December 2026, 5 PM IST.
Read `docs/Horizon_Product_Challenge.pdf` first. We must be able to explain every line on a call.

## Code rules (save these to CLAUDE.md before anything else)

- Very simple code: short cells, plain loops, clear variable names, a comment on every important line.
- No clever one-liners or advanced tricks that I cannot explain.
- Test everything before giving it to me. If something fails, fix it and tell me what changed.

In this project that means: mark cells with `# %%` in normal .py files; no list comprehensions,
lambdas or custom classes; keep each function short (about 25 lines or less).

## Architecture

    Tally XML -> load_data.py -> SQLite -> metrics.py -> sharing.py -> app.py (owner and lender screens)
                                                              |
                                                        assistant.py (Gemini)

Main rule: Python code calculates every number. The AI model never does arithmetic and never
sees the XML or the database.

## Technologies

Python 3.11+, xml.etree.ElementTree, sqlite3, Streamlit, google-genai, python-dotenv, pytest,
streamlit.testing. Ask me before adding any other library.

## Files

    data/shree_ganesh_polymers_tally.xml
    load_data.py  metrics.py  sharing.py  assistant.py  words.py  app.py
    tests/  requirements.txt  .env.example  .gitignore  README.md  DECISIONS.md

Never commit `.env` or the `docs/` folder.

## Reading the XML

- Amounts: negative means debit, positive means credit.
- Payment, receipt and purchase vouchers use ALLLEDGERENTRIES.LIST.
- Sales vouchers use LEDGERENTRIES.LIST for the customer and GST, and
  ALLINVENTORYENTRIES.LIST / ACCOUNTINGALLOCATIONS.LIST for the sales amount. Read both.
- In BILLALLOCATIONS, "New Ref" opens an invoice and "Agst Ref" pays it.
- After loading, check there are 761 vouchers and that each one adds up to zero.

## Definitions (keep assumptions in one settings block and show them on screen)

- Period: 1 December 2025 to 30 November 2026. Ageing is counted on 30 November 2026.
- Sales exclude GST.
- Overdue: unpaid for more than 60 days. This is our assumption; the file has no due dates.
- New loan: Rs 45,00,000 at 11.5% a year for 60 months (our assumption).
- Existing loan: Rs 1,10,000 principal a month plus interest at 11.5% a year.
- Operating profit = sales - (raw material purchases, operator wages, power, salaries, rent,
  freight, repairs) + (closing stock - opening stock).
- DSCR = operating profit / (next 12 months of old loan payments + 12 new EMIs).
- Monthly cash from the business = (change in bank balance + loan principal paid
  + loan interest paid) / 12. This is before income tax and owner's drawings.

## Expected results (tests must check these, within Rs 2)

| Number | Value |
|---|---|
| Total sales | 6,55,78,062.50 |
| June 2026 sales | 46,76,652.50 |
| July 2026 sales | 47,51,200.00 |
| Customers owe us | 1,05,77,473.39 |
| We owe suppliers | 35,12,029.28 |
| Overdue (more than 60 days) | 12,36,267.12 |
| Sunrise Agro unpaid | 21,06,569.04 (8 invoices, last receipt 1 Sep 2026) |
| Existing loan left | 14,80,000.00 |
| Bank balance at end | 66,90,694.35 |
| Top 3 customers, share of sales | 47.9% |
| Operating profit | 1,26,72,006.50 |
| New EMI | 98,966.73 |
| Old loan payments, next 12 months | 14,20,625.00 |
| DSCR | 4.86 |

If your result differs, stop and show me why. Never change an expected value to make a test pass.

## Owner screen

Phone first, plain words, rupees in lakh, with an English / Hindi / Marathi switch.
In this order:
1. Money in the bank and money customers owe.
2. Who to call first, and why.
3. Can I afford the loan? Sliders for amount and years, monthly payment, effect on monthly cash.
4. Why did sales drop in June and July? Show the facts and a box for the owner's own reason.
   Do not invent a reason.
5. What to share: one switch per group, with a preview of what the lender will see.

## Lender screen

Desktop, for someone with 20 minutes.
- Summary first: repayment capacity, monthly sales, existing debt, top 3 customers, late payments,
  warnings.
- Each number can be opened to show the voucher numbers behind it.
- A list of things to ask the owner for.
- Decision buttons: approve, approve with conditions, decline. A person decides, never the AI.

Warnings (calculate from the data where possible):
- Sunrise Agro has paid nothing since 1 September but is still being supplied.
- The capital account is in the name of Rajesh Mehta; the applicant is Mr. Kulkarni.
- No income tax, owner's drawings or depreciation entries.
- Opening balances do not tally (difference Rs 16,58,600).
- The bank balance went below zero in January.
- No PC granules were bought, though Switch housing (PC) is about 28% of sales.
- There is Rs 66.9 lakh in the bank, so why borrow Rs 45 lakh?

## Sharing rules

Groups: sales, customer names, unpaid invoices, existing loan, costs and profit, bank balance.
- All lender data comes through one function in sharing.py. This includes the AI's data.
- Show a number or warning only if every group used to calculate it is shared. Otherwise show
  "Not shared" with a Request button.
- If customer names are off, show Customer 1, Customer 2 and so on, in every place.
- Test each switch: the hidden values must not appear on lender screens or in AI answers.

## AI assistant

1. The questions in the brief are buttons that work with no API key, using fixed answer templates.
2. For a typed question, the model picks one function name from a list. Code checks the name is
   on the list, runs it (lender side only through sharing.py), and gives the result to the model.
3. The model answers in the chosen language using only that result.
4. Code checks that every number in the answer is in the result. If not, show the template answer.
5. Every answer shows its source voucher numbers.
6. If no function fits, say it cannot be answered from this data.

Read the model name from GEMINI_MODEL in `.env`, default `gemini-3.5-flash-lite`. Check the
current official Gemini docs before writing the API call.

## How to work

Build in these steps. After each step, run the tests, explain what you did in plain words, and
wait for me:
1. load_data.py
2. metrics.py and tests against the expected results
3. Owner screen
4. Sharing and lender screen
5. AI assistant
6. README, .env.example and steps to deploy on Streamlit Community Cloud

When there is a real design choice, give me two options in two lines each and let me choose.
Write my choice and reason in DECISIONS.md.
Do not write the credit note or the architecture page unless I ask.
Test by running the code (pytest, and streamlit.testing.v1.AppTest for screens). Tell me what you
could not test, such as phone layout or translation quality, so I can check it.
