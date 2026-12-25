# Decisions

Design choices we made, the options we compared, and why.

## 1. Repayment capacity on the lender screen: show both DSCR numbers

- **Options compared**
  - A: lead with DSCR 4.86 (our prompt's definition, based on operating profit) and put the
    cash-based figure underneath as a stricter check.
  - B: show DSCR 4.86 (profit) and 2.23 (cash) side by side, each with a one-line label.
- **Chosen:** B.
- **Reason:** 4.86 on its own looks very safe, but it counts sales that customers have not paid for yet. 2.23 counts the cash that came in. A lender needs both to see that repayment depends on collecting dues.
- **Background:** operating profit counts Rs 1.06 crore of sales that customers have not paid yet,
  and is before income tax, drawings and depreciation (none are in the books). The cash version
  uses (yearly cash from the business) / (next 12 months of old loan + 12 new EMIs).

## 2. Days below zero in the bank: calendar days

- **Chosen by:** us, after checking by hand.
- **Rule:** count every calendar day the bank ended below zero. A day with no bank entries keeps
  the previous day's balance. Result: 39 days between 7 Jan and 27 Mar 2026.
- **Reason:** counting only days with entries (24 days) understates how long the account was
  overdrawn.

## 3. "Balance after supplier and GST dues", not "free cash"

- **Rule:** bank balance - unpaid supplier invoices - GST due = Rs 26.9 lakh. Always shown next to
  what customers still owe (Rs 1.06 crore).
- **Reason:** the word "free" suggests spare money. Customer money still to come in is not counted,
  so the number alone would mislead in both directions.

## 4. Profit-to-cash table on the lender screen

- **Rule:** cash from the business + unpaid customer invoices - unpaid supplier invoices - GST due
  + stock increase = operating profit (tested within Rs 2).
- **Result:** the lines add up to Rs 0.12 less than operating profit. That Rs 0.12 is exactly the
  1-paisa rounding in 16 vouchers of the Tally file, and it is shown as its own line.
- **Reason:** it shows a lender where the profit is sitting (mostly in unpaid customer invoices),
  which explains why the profit-based and cash-based DSCR differ.

## 5. Streamlit version: upgrade and pin

- **Options compared:** upgrade to the latest Streamlit and pin it, or stay on 1.45.1.
- **Chosen:** upgrade, pinned at 1.69.0 in requirements.txt.
- **Reason:** Streamlit Cloud then runs exactly the version we tested, and the official docs
  match our code.

## 6. Owner and lender screens: one switch at the top of app.py

- **Options compared:** a switch at the top of one page, or two Streamlit pages.
- **Chosen:** a switch at the top.
- **Reason:** simplest code, and it is visible on a phone (a sidebar is hidden on phones).

## 7. Loan section: "cash left each month"

- **Options compared:** cash left after both loans, or the new EMI as a % of monthly cash.
- **Chosen:** monthly cash - old loan (next-12-month average) - new EMI = cash left.
  At Rs 45 lakh for 5 years: 4.84 - 1.18 - 0.99 = Rs 2.67 lakh a month.
- **Reason:** the owner is still paying the old loan, so leaving it out would overstate what he
  can afford. Labelled "before income tax and the money you take home".

## 8. The owner's June/July reason: kept for this session only

- **Options compared:** keep it in the browser session, or save it to a file.
- **Chosen:** session only (`persist_state="session"`, so it survives a switch to the lender view).
- **Reason:** enough for the demo, where both sides run in one app. A file on Streamlit Cloud
  could be reset or shared by every visitor.

## 9. Share switches start off (our default, open to change)

- **Rule:** all six switches start off; nothing reaches the lender until the owner turns it on.
- **Reason:** the brief says the owner decides what to share. Starting with everything on would
  make that decision for him.

## 10. Wording: "unpaid for more than 60 days", never "late"

- **Chosen by:** us. The books have no due dates, so we cannot say a bill is late. Every screen
  and all three languages say "unpaid for more than 60 days". A test checks no sentence says
  "late" (or देर / उशिर / उशीर).

## 11. Sharing table (which switches each lender number needs)

- **Rule:** a number or warning is shown only when every group used to calculate it is shared.
  The full table is `NEEDS` in sharing.py; it was agreed before step 4 was built.
- **W2 (capital account name) and W4 (opening balances):** this data is in none of the six groups.
  - Options: show only when all six are shared / always show / add a 7th group.
  - Chosen: only when all six are shared. Reason: strict, simple, and no new group.
- **W3 (no income tax, drawings or depreciation entries):**
  - Options: needs costs and profit / needs all six.
  - Chosen: costs and profit. Reason: missing expenses change the profit.
- **Warning checks are listed even when not shared:** each of the 7 checks always shows its
  name, with either the result or "Not shared". Showing only raised warnings would tell the lender
  that a hidden warning exists.
- **Tightened after the step 4 review: GST due and "balance after supplier and GST dues" now need
  the same five groups as the profit-to-cash table** (sales, costs and profit, bank, existing loan,
  unpaid bills). Reason: profit = cash + customers owe − suppliers owed − GST + stock change. With
  fewer groups, a lender could solve that line for a hidden number to the paisa (e.g. customers
  owe − suppliers owed with unpaid bills off, or the loan payments with the loan off).
- **Switch values:** only a real `True` counts as shared (`is True`), so a stray value set by code
  cannot unlock data.
- **Known limit, accepted:** with sales off, voucher numbers in other drill-downs still let a careful
  reader count sales bills (not amounts). Low risk; mention it on the call.

## 12. Hidden customer names: numbered A-Z

- **Options:** number customers in A-Z order of their real names, or by sales (biggest first).
- **Chosen:** A-Z. Reason: reveals no number, even when sales are hidden. The same customer has
  the same number everywhere. (The owner's statement is never rewritten; see decision 15.)

## 13. Lender requests reach the owner

- **Rule:** each "Not shared" item has a Request button. The owner sees a notice at the top and
  a "Share it / Not now" box in section 5. The lender sees "waiting" or "owner said not now".
  Kept for the session only, like the owner's reason (decision 8).

## 14. Owner's June-July reason on the lender screen

- **Rule:** needs the sales switch. Shown under the title "Owner's statement (his own words, not
  checked against the books)". It is sent only when he ticks it (decision 15).

## 15. Sending the owner's reason: his own tick, his exact words

- **Options offered:** A. hide the statement when names are hidden; B. also swap first words and
  other capitals for "Customer N".
- **Chosen: neither (the user's own design).** A separate switch, "Send my reason to the lender",
  starts off. When it is on, the owner sees the exact text the lender will get. If customer names
  are not shared and the text holds a customer's first word (whole word, any capitals), he is
  warned and nothing is sent until he removes it. His words are never rewritten. A note asks him
  to check for nicknames and Hindi or Marathi spellings, which the check cannot catch.
- **Reason:** the owner stays in control of his own words, nothing is changed behind his back, and
  the limit of the check is told to him openly instead of hidden.
- **Known limit:** a common word that is also a customer's first word (for example "Bharat" or
  "Sai") blocks sending until he rewords it.

## 16. The AI assistant (step 5)

- **Rules set by us before building:**
  - the owner's reason is shown as plain text on both screens and is never sent to the model;
  - the model writes numbers with the digits 0-9 only;
  - figures and voucher numbers from code are shown under every answer;
  - no key, a failed call or a usage limit shows the fixed answer;
  - tests use a fake model.
- **How a typed question works:**
  1. The model picks one function name from a fixed list (Gemini's enum output). Code rejects any
     other reply.
  2. Code runs the function. The lender's functions get only the view from sharing.py.
  3. The model writes 2-4 sentences from those figures.
  4. Code checks every number and rejects digits other than 0-9. If anything fails, the fixed
     answer is shown, with a note saying why.
- **Our defaults, open to change:**
  - **The owner's reason:** the assistant's copy of the view swaps the reason for a fixed note.
    Only "was a reason sent?" is kept, so the "ask for his reason" line still works.
  - **A lender answer is removed when the owner changes the switches.** Reason: an old answer could
    still show data that is no longer shared.
  - **A function for unpaid bills on the lender side** ("unpaid"), beyond the brief's four
    questions. Reason: receivables are a main credit check and were otherwise not reachable by a
    typed question.
  - **The lender's brief question "Are any of them paying late?"** is kept word for word on its
    button (it is her question). The answer says "unpaid for more than 60 days", as in decision 10.
  - **A typed question with no key or a failed call** (decided after the step 5 review): there is no
    fixed answer to show, because no function was picked yet.
    - Options: A. keep a notice that points to the buttons; B. match words in the question with
      code to pick a fixed answer.
    - **Chosen: A.** Reason: the buttons already answer the brief's questions without the AI, and
      word lists in three languages could pick the wrong question. (This was Claude's recommended
      reason, which we accepted; replace it with our own words if different.)
- **Added after the step 5 review (our rules):**
  - **Fixed answers only for loan, debt and sales_drop.** The model only picks the function; the
    screen always shows our fixed words. Reason: loan, repayment and the June-July facts are too
    important to be worded by a model.
  - **The fixed loan and debt answers name the amount, years and rate**; the owner's answer
    points to the sliders under "Can I afford the loan?" for another amount.
  - **The number check reads the minus sign**, so a dropped or added minus is rejected. Both
    screens now write negatives the same way: -₹14.03 lakh and -₹14,03,433.16.
  - **Units the figures do not use are rejected**: crore, करोड़, कोटी, thousand, हज़ार, and lakh on
    the lender side, which uses full rupees.
  - **An answer is removed when what it depends on changes:** the switches, the reason tick or
    (owner side) the language.
  - **Lender answers use whatever is shared.** For example, the debt answer still works with the
    bank off and says "DSCR from cash is not shared (needs: Bank balance)".
- **Known limits:**
  - The number check cannot see two correct numbers in the wrong places. That is why the figures
    are shown under every answer.
  - Numbers in words ("about one lakh") are not checked.
  - A number from a label (60 days, 12 months, 11.5%) is allowed anywhere in an answer.