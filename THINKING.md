# THINKING

## 1. Credit note: Shree Ganesh Polymers, ₹45 lakh machine loan

**Recommendation:** Do not sanction yet. The business can likely carry the loan, but the books cannot be relied on until the conditions below are met.

**Request:** ₹45 lakh, assumed 5 years at 11.5%, EMI ₹98,967. Books: 1 Dec 2025 to 30 Nov 2026.

**For**
- Sales of ₹6.56 crore (without GST). June and July were about 16% below the other months; from August sales were ₹54 to 62 lakh a month.
- Repayment cover (DSCR): 4.86 from profit, 2.23 from cash.
- Existing term loan is small (₹14.80 lakh) and ends in about 14 months.

**Against**
- Top 3 customers are 47.9% of sales.
- Sunrise Agro owes ₹21.07 lakh, has paid nothing since 1 Sep 2026, and was still supplied.
- The bank balance was below zero on 39 days (7 Jan to 27 Mar 2026), lowest minus ₹14.03 lakh, with no overdraft in the books.
- ₹66.91 lakh is in the bank, but only about ₹26.9 lakh is left after suppliers and GST dues.
- Records: the capital account is in the name of Rajesh Mehta, not Mr. Kulkarni. Opening balances differ by ₹16.59 lakh. No income tax, drawings or depreciation. No PC granules bought, although a PC part is 28.4% of sales.

**Stress checks (rough)**
- Sales 16% lower all year, raw material and freight falling in step, other costs unchanged: profit cover falls to about 3.0. If all the lost profit came out of cash, cash cover would be about 0.4, which does not cover repayments.
- Sunrise's ₹21.07 lakh written off against profit: profit cover about 4.1.

**Conditions before sanction**
1. Ownership proof explaining the capital account name.
2. Opening balance sheet, income tax returns and bank statements.
3. Records showing where the PC raw material comes from.
4. A recovery plan for Sunrise, and no more credit to them until it is paid down.
5. Machine quotation, the owner's own contribution, and a charge on the machine.

**What would change our view:** we would approve if documents explain the owner name, opening balances and PC raw material, and Sunrise starts paying. We would decline if the bank statements do not match the books.

## 2. AI architecture

```mermaid
flowchart LR
  X[Tally XML] --> L[load_data.py] --> D[(SQLite)] --> M[metrics.py: every number]
  M --> O[Owner screen]
  M --> G[sharing.py: lender_view]
  S[Owner's six switches] --> G
  G --> N[Lender screen]
  Q[Question] --> A[assistant.py]
  M -- owner side --> A
  G -- lender side --> A
  A <--> AI[Gemini: picks a function, words the answer]
  A --> R[Checked answer with figures and vouchers]
```

**Data model:** `ledgers`, `stock_items`, `vouchers`, `entries` (ledger lines), `bills` (invoice and payment links), `inventory` (items on a voucher). 761 vouchers.

**Answering:** The main questions are buttons with fixed answers built by code. For a typed question, Gemini picks one function from a fixed list; Python runs it. Gemini may then word the result, except for loan, debt and June-July sales, which stay fixed. It never does arithmetic and never sees the raw data.

**Correctness and testing:** Code rejects an AI answer containing a number that is not in the figures, and shows the fixed answer instead. More than 150 automated tests cover the calculations, sharing rules, screens and assistant (with a fake model). Not tested: live Gemini answers, a real phone, Hindi and Marathi with a native speaker.

**Access control:** All lender data, including the assistant's, comes from one function, `lender_view`. A figure is shown only if every group used to calculate it is shared, so hidden figures cannot be worked out from shown ones. Customer names can be replaced by aliases. The owner's own words are sent only if he ticks the box. There is no login: the Owner/Lender switch stands in for one.

## 3. Choices

**Designed for:** an owner on a phone who is not an accountant (plain words, lakh, three languages), and a credit officer with about 20 minutes (summary first, each number traceable to vouchers).

**Why Python calculates everything:** a wrong number costs more than a less fluent answer.

**Left out:** login and saved data, uploading other Tally files, and any loan decision by AI. With one company's file and little time, we put correct numbers and sharing rules first. A login would not change what either screen shows, other Tally files need their own checks, and a person must be accountable for a loan decision.

**Test next:** whether an owner understands the sharing switches; whether a credit officer finds the warnings quickly; live Gemini answers; a second company's Tally file.

## 4. Who did what

- Tushar Patange: planned the project with Claude, directed Claude Code, and published the repo.
# THINKING

## 1. Credit note: Shree Ganesh Polymers, ₹45 lakh machine loan

**Recommendation:** Do not sanction yet. The business can likely carry the loan, but the books cannot be relied on until the conditions below are met.

**Request:** ₹45 lakh, assumed 5 years at 11.5%, EMI ₹98,967. Books: 1 Dec 2025 to 30 Nov 2026.

**For**
- Sales of ₹6.56 crore (without GST). June and July were about 16% below the other months; from August sales were ₹54 to 62 lakh a month.
- Repayment cover (DSCR): 4.86 from profit, 2.23 from cash.
- Existing term loan is small (₹14.80 lakh) and ends in about 14 months.

**Against**
- Top 3 customers are 47.9% of sales.
- Sunrise Agro owes ₹21.07 lakh, has paid nothing since 1 Sep 2026, and was still supplied.
- The bank balance was below zero on 39 days (7 Jan to 27 Mar 2026), lowest minus ₹14.03 lakh, with no overdraft in the books.
- ₹66.91 lakh is in the bank, but only about ₹26.9 lakh is left after suppliers and GST dues.
- Records: the capital account is in the name of Rajesh Mehta, not Mr. Kulkarni. Opening balances differ by ₹16.59 lakh. No income tax, drawings or depreciation. No PC granules bought, although a PC part is 28.4% of sales.

**Stress checks (rough)**
- Sales 16% lower all year, raw material and freight falling in step, other costs unchanged: profit cover falls to about 3.0. If all the lost profit came out of cash, cash cover would be about 0.4, which does not cover repayments.
- Sunrise's ₹21.07 lakh written off against profit: profit cover about 4.1.

**Conditions before sanction**
1. Ownership proof explaining the capital account name.
2. Opening balance sheet, income tax returns and bank statements.
3. Records showing where the PC raw material comes from.
4. A recovery plan for Sunrise, and no more credit to them until it is paid down.
5. Machine quotation, the owner's own contribution, and a charge on the machine.

**What would change our view:** we would approve if documents explain the owner name, opening balances and PC raw material, and Sunrise starts paying. We would decline if the bank statements do not match the books.

## 2. AI architecture

```mermaid
flowchart LR
  X[Tally XML] --> L[load_data.py] --> D[(SQLite)] --> M[metrics.py: every number]
  M --> O[Owner screen]
  M --> G[sharing.py: lender_view]
  S[Owner's six switches] --> G
  G --> N[Lender screen]
  Q[Question] --> A[assistant.py]
  M -- owner side --> A
  G -- lender side --> A
  A <--> AI[Gemini: picks a function, words the answer]
  A --> R[Checked answer with figures and vouchers]
```

**Data model:** `ledgers`, `stock_items`, `vouchers`, `entries` (ledger lines), `bills` (invoice and payment links), `inventory` (items on a voucher). 761 vouchers.

**Answering:** The main questions are buttons with fixed answers built by code. For a typed question, Gemini picks one function from a fixed list; Python runs it. Gemini may then word the result, except for loan, debt and June-July sales, which stay fixed. It never does arithmetic and never sees the raw data.

**Correctness and testing:** Code rejects an AI answer containing a number that is not in the figures, and shows the fixed answer instead. More than 150 automated tests cover the calculations, sharing rules, screens and assistant (with a fake model). Not tested: live Gemini answers, a real phone, Hindi and Marathi with a native speaker.

**Access control:** All lender data, including the assistant's, comes from one function, `lender_view`. A figure is shown only if every group used to calculate it is shared, so hidden figures cannot be worked out from shown ones. Customer names can be replaced by aliases. The owner's own words are sent only if he ticks the box. There is no login: the Owner/Lender switch stands in for one.

## 3. Choices

**Designed for:** an owner on a phone who is not an accountant (plain words, lakh, three languages), and a credit officer with about 20 minutes (summary first, each number traceable to vouchers).

**Why Python calculates everything:** a wrong number costs more than a less fluent answer.

**Left out:** login and saved data, uploading other Tally files, and any loan decision by AI. With one company's file and little time, we put correct numbers and sharing rules first. A login would not change what either screen shows, other Tally files need their own checks, and a person must be accountable for a loan decision.

**Test next:** whether an owner understands the sharing switches; whether a credit officer finds the warnings quickly; live Gemini answers; a second company's Tally file.

## 4. Who did what

- Tushar Patange: planned the project with Claude, directed Claude Code, and published the repo.
- Akash Rupnar: handled the frontend work:
  - the owner screen for phones, with amounts in lakh, in English, Hindi and Marathi
  - the lender screen: summary first, warnings and source vouchers
  - the sharing switches and the preview of what the lender sees
- Built together before: [ONE THING]
- AI tools used: Claude (planning, review, first draft of this note) and Claude Code (built the app). Chat history attached.

- AI tools used: Claude (planning, review, first draft of this note) and Claude Code (built the app). Chat history attached.