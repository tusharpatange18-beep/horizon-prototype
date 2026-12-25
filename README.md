# Horizon prototype: a ₹45 lakh loan, seen by the owner and the lender

A working prototype for the Horizon Product Challenge. It reads one factory's Tally export and
shows two screens:

- **Owner screen** (Mr. Kulkarni): phone first, plain words, rupees in lakh, English / Hindi / Marathi.
  It covers who owes him money and who to call first, whether he can afford the loan, the June–July
  sales facts with a box for his own reason, and what to share with the lender (with a preview).
- **Lender screen** (Ms. Iyer, credit officer): desktop. A summary first, then details. Each number
  opens to the voucher numbers behind it. It also has warnings, a list of things to ask the owner
  for, and decision buttons (a person decides, never the AI).
- **AI assistant on both screens:** the brief's questions as buttons, plus a box for typed questions.

**The data is made up.** Shree Ganesh Polymers, Mr. Kulkarni and every customer, supplier and
amount come from the fictional Tally file supplied with the challenge
(`data/shree_ganesh_polymers_tally.xml`). No real business is described.

## Run it

You need Python 3.11 or newer. We tested with Python 3.12.

```
python -m venv .venv
.venv\Scripts\activate            (Windows)   or   source .venv/bin/activate   (Mac/Linux)
pip install -r requirements.txt
streamlit run app.py
```

The AI key is optional. Without it, the question buttons still work (they use fixed answers), and
typed questions show a notice. To turn on typed questions, copy `.env.example` to `.env` and put
your Gemini API key in it.

Run the tests (160 of them; they never call the real AI):

```
python -m pytest
```

## How it works

```
Tally XML -> load_data.py -> SQLite (in memory) -> metrics.py -> sharing.py -> app.py (two screens)
                                                                     |
                                                               assistant.py (Gemini)
```

| File | What it does |
|---|---|
| `load_data.py` | Reads the XML into SQLite tables. Checks there are 761 vouchers and that each one adds up to zero. |
| `metrics.py` | Calculates every number. All assumptions are in one `SETTINGS` block. |
| `sharing.py` | The one function that gives the lender data: `lender_view()`. |
| `assistant.py` | The AI assistant. Code calculates; the model only picks a function and words the answer. |
| `words.py` | Every owner-screen text in English, Hindi and Marathi, plus number formats (₹, lakh). |
| `app.py` | The two screens (Streamlit). |
| `DECISIONS.md` | The design choices we made, the options we compared, and why. |

**Python calculates every number.** The AI model never does arithmetic and never sees the XML or
the database.

## The Owner / Lender switch stands in for a login

The switch at the top of the page moves between the two screens. In a real product, the owner
and the lender would each sign in and see only their own screen. Here, both screens run in one
browser session, so:

- anyone with the link can open both screens;
- the owner's choices (what to share, his reason) and the lender's requests and decision are kept
  only for that browser session. They are lost when the page is reloaded, and a second person on
  another device does not see them.

## Our assumptions

The definitions and expected numbers come from our own project prompt, not from the challenge
brief. They are also shown at the bottom of the owner screen.

- **Period:** 1 December 2025 to 30 November 2026. We count how old an unpaid bill is on 30 November 2026.
- **Sales** exclude GST.
- **"Unpaid for more than 60 days"** is our own cut-off. The file has no due dates, so we never call
  a bill "late".
- **New loan:** ₹45,00,000 at 11.5% a year for 60 months, giving an EMI of ₹98,966.73.
- **Existing loan:** ₹1,10,000 principal a month, plus interest at 11.5% a year.
- **Operating profit** = sales − (raw material purchases, operator wages, power, salaries, rent,
  freight, repairs) + (closing stock − opening stock). It is before income tax, owner's drawings
  and depreciation, because the books have none of these.
- **DSCR from profit** = operating profit ÷ (next 12 months of existing loan payments + 12 new EMIs) = 4.86.
- **DSCR from cash** = (change in bank balance + loan principal paid + loan interest paid) ÷ the same
  yearly payments = 2.23. It is shown next to the profit DSCR because profit counts sales customers
  have not paid yet.
- **Days below zero** are calendar days (39 days between 7 January and 27 March 2026).

## Sharing rules

- The owner has six switches: sales, customer names, unpaid bills, existing loan, costs and
  profit, and bank balance. They all start off.
- A number or warning is shown to the lender only if every group used to calculate it is shared.
  Otherwise the lender sees "Not shared" and a Request button, and the request appears on the
  owner screen.
- Some numbers need more than one group. GST due and the balance after dues need the same five
  groups as the profit-to-cash table, because otherwise a hidden number could be worked out from them.
- If customer names are off, customers appear as Customer 1, Customer 2 and so on, everywhere.
- The owner's June–July reason is sent only if he ticks "Send my reason to the lender". He sees the
  exact text first, and his words are never changed. If names are off and his text names a
  customer, nothing is sent until he removes the name.
- The AI assistant gets lender data only through the same `lender_view()` function, and never
  gets the owner's typed reason.

## The AI assistant

- The brief's questions are buttons. They never call the AI, and show a fixed answer built by code.
- For a typed question, Gemini picks one function from a fixed list. Code runs it and then:
  - for most functions, Gemini writes a short answer from the figures that function returned;
  - for loan, debt and the June–July sales, the screen always shows our fixed answer.
- Code checks every AI answer: every number must be one of the figures, and so must any minus sign.
  Only the digits 0–9 are allowed, and no unit the figures don't use (such as crore or thousand). If
  a check fails, the fixed answer is shown with a note saying why.
- Under every answer, the figures and voucher numbers from code are shown.
- With no key, a failed call or the usage limit reached, the fixed answer is shown. A typed
  question shows a notice that points to the buttons.

The model name comes from `GEMINI_MODEL` in `.env`. The default is `gemini-3.5-flash-lite`.

## Known limits

- **Data:**
  - 16 vouchers are off by one paisa (Tally rounding), so the profit-to-cash table falls ₹0.12 short.
  - The opening balances in the file do not tally (a difference of ₹16,58,600). This is shown as a warning.
- **Login:** there is none (see the Owner / Lender switch above).
- **Name check in the owner's reason:**
  - It looks for each customer's first word, so nicknames and names written in Hindi or Marathi
    letters are not caught. The owner is asked to check this himself.
  - Common words that are also a customer's first word (for example "Bharat" or "Sai") block
    sending until he rewords them.
- **Counting from voucher numbers:** with sales not shared, a careful lender could still count
  sales bills (not amounts) from the voucher numbers in other lists.
- **AI number check:**
  - It cannot see two correct numbers in the wrong places. That is why the figures are always
    shown under the answer.
  - It does not check numbers written in words ("about one lakh").
  - A number from a figure's label (60 days, 12 months, 11.5%) is allowed anywhere in an answer.
- **Not tested automatically:** phone layout, how the charts look, the quality of the Hindi and
  Marathi text, and real answers from Gemini. The tests use a fake model.

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub. Do not commit `.env`; it is in `.gitignore`.
2. Go to share.streamlit.io, click **Create app**, then **Yup, I have an app**.
3. Choose the repository and branch, and set the main file path to `app.py`.
4. Open **Advanced settings**:
   - set **Python version** to 3.12;
   - to turn on typed AI questions, paste this into **Secrets**, then click **Save**:

     ```
     GEMINI_API_KEY = "your-key"
     GEMINI_MODEL = "gemini-3.5-flash-lite"
     ```

     Streamlit makes these root-level secrets available as environment variables, which is where
     `assistant.py` reads them.
5. Click **Deploy**. Community Cloud installs the packages from `requirements.txt`.
