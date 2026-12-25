# metrics.py
# Calculates every number used on the screens, from the SQLite database built by load_data.py.
# Each metric returns a dictionary:
#   {"value": the number, "vouchers": voucher numbers behind it, "note": anything else it uses}
# The note says when a number also uses master data (opening balances, stock values) or settings.
# Sign rule from Tally: negative amount = debit, positive amount = credit.

# %% Imports
import datetime

import words  # only for words.rupees, to write amounts in notes as ₹6,55,78,062.50

# %% SETTINGS: every assumption in one place (shown on screen)
SETTINGS = {
    "period_start": "2025-12-01",  # first day of the 12 months in the file
    "period_end": "2026-11-30",  # last day of the 12 months
    "ageing_date": "2026-11-30",  # we count how old an invoice is on this day
    "overdue_days": 60,  # unpaid for MORE than this many days = overdue (our assumption, no due dates in file)
    "new_loan_amount": 4500000,  # Rs 45 lakh new machine loan
    "new_loan_rate": 11.5,  # % per year (our assumption)
    "new_loan_months": 60,  # 5 years (our assumption)
    "old_loan_principal_per_month": 110000,  # existing loan: Rs 1.1 lakh principal each month
    "old_loan_rate": 11.5,  # % per year on the existing loan
    "applicant_name": "Mr. Kulkarni",  # name on the loan application
}

# Ledger names exactly as they appear in the Tally file
SALES_LEDGER = "Sales - Moulded Parts"
BANK_LEDGER = "Union Commerce Bank - CA 4417"
LOAN_LEDGER = "Term Loan - Sahyadri Co-op Bank"
INTEREST_LEDGER = "Interest on Term Loan"
# Costs taken away from sales to get operating profit
COST_LEDGERS = [
    "Purchase - Raw Material",
    "Wages - Machine Operators",
    "Power & Fuel",
    "Salaries",
    "Factory Rent",
    "Freight Outward",
    "Repairs & Maintenance",
]

# %% Small helpers


def result(value, vouchers, note=""):
    """Package a number with the voucher numbers it came from, and a note about other sources."""
    return {"value": value, "vouchers": vouchers, "note": note}


def add_unique(target, new_items):
    """Add items to the target list, skipping any already there (a voucher can post to two ledgers)."""
    for item in new_items:
        if item not in target:
            target.append(item)


def ledger_lines(conn, ledger):
    """All lines posted to one ledger: list of (voucher_number, date, amount), oldest first."""
    # JOIN: take each line from 'entries' and attach the date from its voucher in 'vouchers'
    sql = (
        "SELECT entries.voucher_number, vouchers.date, entries.amount FROM entries"
        " JOIN vouchers ON vouchers.voucher_number = entries.voucher_number"
        " WHERE entries.ledger = ? ORDER BY vouchers.date"
    )
    return conn.execute(sql, (ledger,)).fetchall()


def ledger_total(conn, ledger):
    """Sum of all lines in one ledger (opening balance not included), with the vouchers."""
    total = 0.0
    vouchers = []
    for row in ledger_lines(conn, ledger):
        total = total + row[2]  # row[2] is the amount
        add_unique(vouchers, [row[0]])  # row[0] is the voucher number
    return result(round(total, 2), vouchers)


def opening_balance(conn, ledger):
    """Opening balance of one ledger from the masters."""
    row = conn.execute("SELECT opening_balance FROM ledgers WHERE name = ?", (ledger,)).fetchone()
    return row[0]


def ledgers_in_group(conn, group):
    """Names of all ledgers in one group, e.g. 'Sundry Debtors'."""
    names = []
    for row in conn.execute("SELECT name FROM ledgers WHERE parent = ? ORDER BY name", (group,)):
        names.append(row[0])
    return names


def days_between(earlier, later):
    """Number of days from one 'YYYY-MM-DD' date to another."""
    first = datetime.date.fromisoformat(earlier)  # text -> date
    second = datetime.date.fromisoformat(later)
    return (second - first).days  # subtracting dates gives a gap; .days is its length in days


def share_in_percent(part, whole):
    """part as a % of whole, rounded to 1 decimal. 0 if whole is 0 (avoids dividing by zero)."""
    if whole == 0:
        return 0.0
    return round(part / whole * 100, 1)


# %% Sales


def total_sales(conn):
    """Total sales for the year, without GST. Sales are credits, so they are positive."""
    return ledger_total(conn, SALES_LEDGER)


def sales_in_month(conn, month):
    """Sales in one month, e.g. month='2026-06'. Without GST."""
    total = 0.0
    vouchers = []
    for row in ledger_lines(conn, SALES_LEDGER):
        if row[1][0:7] == month:  # first 7 letters of the date are 'YYYY-MM'
            total = total + row[2]
            vouchers.append(row[0])
    return result(round(total, 2), vouchers)


def all_months():
    """The 12 months of the period as 'YYYY-MM' strings."""
    months = []
    year = int(SETTINGS["period_start"][0:4])
    month = int(SETTINGS["period_start"][5:7])
    for step in range(12):
        months.append(str(year) + "-" + str(month).zfill(2))  # zfill(2) pads 6 to '06'
        month = month + 1
        if month == 13:  # go to January of next year
            month = 1
            year = year + 1
    return months


def monthly_sales(conn):
    """Sales for each of the 12 months: list of {"month", "value", "vouchers", "note"}."""
    rows = []
    for month in all_months():
        one = sales_in_month(conn, month)
        one["month"] = month
        rows.append(one)
    return rows


def sales_by_customer(conn):
    """Sales per customer, biggest first: list of {"customer", "value", "vouchers"}."""
    sql = (
        "SELECT vouchers.party, entries.amount, vouchers.voucher_number FROM entries"
        " JOIN vouchers ON vouchers.voucher_number = entries.voucher_number WHERE entries.ledger = ?"
    )
    totals = {}  # customer name -> total sales
    vouchers = {}  # customer name -> list of voucher numbers
    for row in conn.execute(sql, (SALES_LEDGER,)):
        if row[0] not in totals:
            totals[row[0]] = 0.0
            vouchers[row[0]] = []
        totals[row[0]] = totals[row[0]] + row[1]
        vouchers[row[0]].append(row[2])
    pairs = []
    for name in totals:
        pairs.append((round(totals[name], 2), name))  # (amount, name)
    pairs.sort(reverse=True)  # tuples sort by their first item (amount), biggest first
    rows = []
    for pair in pairs:
        rows.append({"customer": pair[1], "value": pair[0], "vouchers": vouchers[pair[1]]})
    return rows


def top3_customers(conn):
    """The 3 biggest customers by sales (same format as sales_by_customer)."""
    return sales_by_customer(conn)[0:3]


def top3_share(conn):
    """Share of total sales (in %) coming from the 3 biggest customers."""
    top3_total = 0.0
    vouchers = []
    for row in top3_customers(conn):
        top3_total = top3_total + row["value"]
        add_unique(vouchers, row["vouchers"])
    share = share_in_percent(top3_total, total_sales(conn)["value"])
    return result(share, vouchers)


def item_share_of_sales(conn, item):
    """Share of total sales (in %) from one stock item, e.g. 'Switch housing (PC)'."""
    sql = (
        "SELECT inventory.amount, inventory.voucher_number FROM inventory"
        " JOIN vouchers ON vouchers.voucher_number = inventory.voucher_number"
        " WHERE vouchers.voucher_type = 'Sales' AND inventory.item = ?"
    )
    total = 0.0
    vouchers = []
    for row in conn.execute(sql, (item,)):
        total = total + row[0]
        vouchers.append(row[1])
    return result(share_in_percent(total, total_sales(conn)["value"]), vouchers)


# %% Invoices: who owes what


def bill_rows(conn, group):
    """Every invoice line (New Ref or Agst Ref) for ledgers in one group, oldest first."""
    # Two JOINs: one to get the voucher date, one to keep only ledgers in the asked group
    sql = (
        "SELECT bills.ledger, bills.bill_name, bills.bill_type, bills.amount,"
        " vouchers.date, vouchers.voucher_number FROM bills"
        " JOIN vouchers ON vouchers.voucher_number = bills.voucher_number"
        " JOIN ledgers ON ledgers.name = bills.ledger"
        " WHERE ledgers.parent = ? ORDER BY vouchers.date"
    )
    return conn.execute(sql, (group,)).fetchall()


def invoice_book(conn, group):
    """One record per invoice: who, when, how much is still left, and when it was paid.
    New Ref and Agst Ref amounts have opposite signs, so adding them gives what is still owed.
    This also works for part-payments, although this file has none."""
    book = {}  # (party, invoice number) -> record
    for row in bill_rows(conn, group):
        party, name, bill_type, amount, date, voucher = row  # unpack the 6 columns
        key = (party, name)  # same invoice number could exist for two parties, so use both
        if key not in book:
            book[key] = {"invoice": name, "party": party, "date": None, "voucher": None,
                         "left": 0.0, "paid_dates": [], "paid_vouchers": []}
        record = book[key]
        record["left"] = record["left"] + amount
        if bill_type == "New Ref":  # the invoice itself
            record["date"] = date
            record["voucher"] = voucher
        else:  # 'Agst Ref' = a payment against it
            record["paid_dates"].append(date)
            record["paid_vouchers"].append(voucher)
    return book


def is_overdue(age_days):
    """Overdue means unpaid for MORE than the overdue days in SETTINGS (60 days is not overdue, 61 is)."""
    return age_days > SETTINGS["overdue_days"]


def unpaid_invoices(conn, group):
    """Invoices with money still owed, for 'Sundry Debtors' or 'Sundry Creditors', oldest first."""
    invoices = []
    for record in invoice_book(conn, group).values():  # book is filled oldest invoice first
        amount_left = abs(round(record["left"], 2))
        if amount_left > 0 and record["date"] is not None:  # skip paid ones, and payments with no invoice
            age = days_between(record["date"], SETTINGS["ageing_date"])  # how many days old
            invoices.append({"invoice": record["invoice"], "party": record["party"],
                             "date": record["date"], "amount": amount_left,
                             "age_days": age, "voucher": record["voucher"]})
    return invoices


def total_of_invoices(invoices):
    """Add up a list of invoices and collect their voucher numbers."""
    total = 0.0
    vouchers = []
    for invoice in invoices:
        total = total + invoice["amount"]
        vouchers.append(invoice["voucher"])
    return result(round(total, 2), vouchers)


def customers_owe(conn):
    """Total money customers still owe us (unpaid sales invoices, with GST)."""
    return total_of_invoices(unpaid_invoices(conn, "Sundry Debtors"))


def we_owe_suppliers(conn):
    """Total money we still owe suppliers (unpaid purchase invoices, with GST)."""
    return total_of_invoices(unpaid_invoices(conn, "Sundry Creditors"))


def group_balance(conn, group):
    """Closing balance of a whole group from the ledgers (a cross-check for the invoice totals)."""
    total = 0.0
    for name in ledgers_in_group(conn, group):
        total = total + opening_balance(conn, name) + ledger_total(conn, name)["value"]
    return round(total, 2)


def overdue_invoices(conn):
    """Customer invoices unpaid for more than SETTINGS['overdue_days'] days."""
    overdue = []
    for invoice in unpaid_invoices(conn, "Sundry Debtors"):
        if is_overdue(invoice["age_days"]):
            overdue.append(invoice)
    return overdue


def overdue_total(conn):
    """Total of all overdue customer invoices."""
    return total_of_invoices(overdue_invoices(conn))


# %% Customers: who to call first


def last_receipt(conn, party):
    """Date and voucher of the last payment received from one customer. (None, None) if never."""
    sql = (
        "SELECT date, voucher_number FROM vouchers WHERE voucher_type = 'Receipt'"
        " AND party = ? ORDER BY date DESC LIMIT 1"
    )
    row = conn.execute(sql, (party,)).fetchone()  # DESC LIMIT 1 = only the newest one
    if row is None:
        return (None, None)
    return (row[0], row[1])


def sales_after(conn, party, date):
    """Sales invoices made to one customer after a given date (still being supplied?)."""
    sql = (
        "SELECT voucher_number FROM vouchers WHERE voucher_type = 'Sales'"
        " AND party = ? AND date > ? ORDER BY date"
    )
    vouchers = []
    for row in conn.execute(sql, (party, date)):
        vouchers.append(row[0])
    return vouchers


def customer_dues(conn, party):
    """Everything about one customer's unpaid invoices, for the 'who to call' list."""
    unpaid = []
    overdue = []
    for invoice in unpaid_invoices(conn, "Sundry Debtors"):
        if invoice["party"] == party:
            unpaid.append(invoice)
            if is_overdue(invoice["age_days"]):
                overdue.append(invoice)
    oldest_age = 0
    if len(unpaid) > 0:
        oldest_age = unpaid[0]["age_days"]  # list is sorted oldest first
    dues = {"customer": party, "unpaid": total_of_invoices(unpaid),
            "overdue": total_of_invoices(overdue), "invoice_count": len(unpaid),
            "oldest_age_days": oldest_age}
    add_payment_facts(conn, dues)
    return dues


def add_payment_facts(conn, dues):
    """Add to a customer's dues: last payment, days since it, and bills sent after it."""
    party = dues["customer"]
    receipt_date, receipt_voucher = last_receipt(conn, party)
    dues["last_receipt_date"] = receipt_date
    dues["last_receipt_voucher"] = receipt_voucher
    if receipt_date is None:  # never paid this year: count every bill and leave days empty
        dues["days_since_last_receipt"] = None
        # "0000-00-00" is earlier than every real date, so this counts all of the customer's bills
        dues["bills_since_last_receipt"] = sales_after(conn, party, "0000-00-00")
    else:
        dues["days_since_last_receipt"] = days_between(receipt_date, SETTINGS["ageing_date"])
        dues["bills_since_last_receipt"] = sales_after(conn, party, receipt_date)


def call_first_list(conn):
    """Customers who owe money, most overdue first (then most unpaid)."""
    all_dues = {}  # customer name -> dues
    order = []  # (overdue, unpaid, name) so sorting uses overdue first, then unpaid
    for party in ledgers_in_group(conn, "Sundry Debtors"):
        dues = customer_dues(conn, party)
        if dues["unpaid"]["value"] > 0:
            all_dues[party] = dues
            order.append((dues["overdue"]["value"], dues["unpaid"]["value"], party))
    order.sort(reverse=True)  # biggest overdue first; if equal, biggest unpaid first
    rows = []
    for item in order:
        rows.append(all_dues[item[2]])  # item[2] is the customer name
    return rows


def average_days_to_pay(conn, party):
    """Average days from invoice to payment, over the customer's fully paid invoices (1 decimal)."""
    total_days = 0
    count = 0
    vouchers = []
    for record in invoice_book(conn, "Sundry Debtors").values():
        fully_paid = round(record["left"], 2) == 0 and len(record["paid_dates"]) > 0
        if record["party"] == party and fully_paid and record["date"] is not None:
            last_paid = record["paid_dates"][-1]  # [-1] = last item in the list
            total_days = total_days + days_between(record["date"], last_paid)
            count = count + 1
            add_unique(vouchers, [record["voucher"]] + record["paid_vouchers"])
    if count == 0:
        return result(None, [], "No paid invoices")
    return result(round(total_days / count, 1), vouchers)


# %% Bank


def bank_balance(conn):
    """Money in the bank at the end. Tally shows a bank balance as a debit (negative), so we flip it."""
    lines = ledger_total(conn, BANK_LEDGER)
    opening = opening_balance(conn, BANK_LEDGER)
    closing = opening + lines["value"]
    note = "Also uses the opening bank balance of " + words.rupees(-opening) + " from the ledger master."
    return result(round(-closing, 2), lines["vouchers"], note)


def bank_day_balances(conn):
    """Bank balance at the end of each day, and the vouchers of each day.
    Returns two dictionaries: date -> balance, and date -> voucher list."""
    balance = -opening_balance(conn, BANK_LEDGER)  # positive = money in the bank
    day_end = {}
    day_vouchers = {}
    for row in ledger_lines(conn, BANK_LEDGER):  # oldest first
        balance = balance - row[2]  # a debit (negative amount) means money came in, so subtract
        day_end[row[1]] = balance  # overwritten by each later line that day, so it ends as the day's last balance
        if row[1] not in day_vouchers:
            day_vouchers[row[1]] = []
        day_vouchers[row[1]].append(row[0])
    return day_end, day_vouchers


def lowest_bank_balance(conn):
    """Lowest end-of-day bank balance in the year, the date it happened and that day's vouchers."""
    day_end, day_vouchers = bank_day_balances(conn)
    lowest_date = None
    for date in day_end:
        if lowest_date is None or day_end[date] < day_end[lowest_date]:
            lowest_date = date
    if lowest_date is None:  # no bank lines at all
        return result(None, [], "No bank entries")
    answer = result(round(day_end[lowest_date], 2), day_vouchers[lowest_date])
    answer["date"] = lowest_date
    return answer


def negative_calendar_days(conn):
    """Every calendar day in the period on which the bank ended below zero, and the vouchers
    on those days. A day with no bank entries keeps the balance of the day before."""
    day_end, day_vouchers = bank_day_balances(conn)
    balance = -opening_balance(conn, BANK_LEDGER)  # balance before the first day
    day = datetime.date.fromisoformat(SETTINGS["period_start"])
    last_day = datetime.date.fromisoformat(SETTINGS["period_end"])
    negative_dates = []
    vouchers = []
    while day <= last_day:  # walk through every calendar day
        text = day.isoformat()  # date -> 'YYYY-MM-DD', the same form as in the database
        if text in day_end:  # bank entries on this day: use that day's closing balance
            balance = day_end[text]
            if balance < 0:
                add_unique(vouchers, day_vouchers[text])
        if balance < 0:
            negative_dates.append(text)
        day = day + datetime.timedelta(days=1)  # move to the next day
    return negative_dates, vouchers


def days_below_zero(conn):
    """How many calendar days the bank was below zero, the first and last such day, and vouchers."""
    negative_dates, vouchers = negative_calendar_days(conn)
    answer = result(len(negative_dates), vouchers, "Calendar days, counted at the end of each day.")
    answer["first_date"] = None
    answer["last_date"] = None
    if len(negative_dates) > 0:
        answer["first_date"] = negative_dates[0]
        answer["last_date"] = negative_dates[-1]  # [-1] = last item in the list
    return answer


def gst_owed(conn):
    """GST collected but not yet paid to the government at the end (Duties & Taxes ledgers)."""
    total = 0.0
    vouchers = []
    for name in ledgers_in_group(conn, "Duties & Taxes"):
        lines = ledger_total(conn, name)
        total = total + opening_balance(conn, name) + lines["value"]
        add_unique(vouchers, lines["vouchers"])
    return result(round(total, 2), vouchers)  # credit (positive) = we owe it


def balance_after_dues(conn):
    """'Balance after supplier and GST dues': bank balance - unpaid supplier invoices - GST due.
    Always show it next to what customers still owe (the 'customers_owe' key), so it is not
    read as spare money: customer money still to come in is not counted here."""
    bank = bank_balance(conn)
    suppliers = we_owe_suppliers(conn)
    gst = gst_owed(conn)
    left = bank["value"] - suppliers["value"] - gst["value"]
    vouchers = list(bank["vouchers"])  # list(...) makes a copy, so the bank list is not changed
    add_unique(vouchers, suppliers["vouchers"])
    add_unique(vouchers, gst["vouchers"])
    answer = result(round(left, 2), vouchers, bank["note"])
    answer["customers_owe"] = customers_owe(conn)  # shown next to it on screen
    return answer


# %% Loans


def existing_loan_left(conn):
    """Existing term loan still to repay. A loan is a credit (positive) in Tally."""
    lines = ledger_total(conn, LOAN_LEDGER)
    opening = opening_balance(conn, LOAN_LEDGER)
    note = "Also uses the opening loan balance of " + words.rupees(opening) + " from the ledger master."
    return result(round(opening + lines["value"], 2), lines["vouchers"], note)


def loan_paid_this_year(conn):
    """Principal and interest paid on the existing loan during the year (as positive numbers)."""
    principal = ledger_total(conn, LOAN_LEDGER)
    interest = ledger_total(conn, INTEREST_LEDGER)
    return {"principal": result(-principal["value"], principal["vouchers"]),
            "interest": result(-interest["value"], interest["vouchers"])}


def old_loan_next_12_months(conn):
    """Principal + interest due on the existing loan over the next 12 months (a forecast).
    Each month: interest on the balance left, then Rs 1.1 lakh principal."""
    loan = existing_loan_left(conn)
    balance = loan["value"]
    monthly_rate = SETTINGS["old_loan_rate"] / 100 / 12
    total = 0.0
    for month in range(12):
        interest = balance * monthly_rate
        principal = min(SETTINGS["old_loan_principal_per_month"], balance)  # never pay more than is left
        total = total + principal + interest
        balance = balance - principal
    note = "Forecast from the loan left (these vouchers) and the loan terms in SETTINGS."
    return result(round(total, 2), loan["vouchers"], note)


def emi(amount, yearly_rate, months):
    """Equal monthly payment for a loan: amount * r * (1+r)^n / ((1+r)^n - 1)."""
    if yearly_rate == 0:  # no interest: just split the amount equally
        return round(amount / months, 2)
    r = yearly_rate / 100 / 12  # monthly interest rate
    growth = (1 + r) ** months  # ** means 'to the power of', so this is (1+r)^n
    return round(amount * r * growth / (growth - 1), 2)


# %% Profit and repayment capacity


def stock_change(conn):
    """Closing stock value minus opening stock value, from the stock masters (no vouchers back it).
    Tally stores stock as debits (negative), so we flip the signs."""
    row = conn.execute("SELECT SUM(opening_value), SUM(closing_value) FROM stock_items").fetchone()
    opening = -row[0]
    closing = -row[1]
    return round(closing - opening, 2)


def operating_profit(conn):
    """Sales - listed costs + (closing stock - opening stock). Before tax, drawings and depreciation."""
    sales = total_sales(conn)
    profit = sales["value"]
    vouchers = list(sales["vouchers"])  # copy, so we do not change the sales list
    for ledger in COST_LEDGERS:
        cost = ledger_total(conn, ledger)
        profit = profit + cost["value"]  # costs are debits (negative), so adding takes them away
        add_unique(vouchers, cost["vouchers"])  # payroll vouchers post to two ledgers
    change = stock_change(conn)
    profit = profit + change
    note = ("Includes stock change of " + words.rupees(change) + " from the owner's stock values"
            " (no vouchers). Before income tax, drawings and depreciation (none in the books).")
    return result(round(profit, 2), vouchers, note)


def yearly_debt_payments(conn, amount, yearly_rate, months):
    """Next 12 months of old loan payments + 12 payments of the new loan."""
    old = old_loan_next_12_months(conn)
    return round(old["value"] + 12 * emi(amount, yearly_rate, months), 2)


def dscr(conn, amount, yearly_rate, months):
    """Debt service cover: operating profit / (next 12 months of old loan + 12 new EMIs)."""
    profit = operating_profit(conn)
    old = old_loan_next_12_months(conn)
    vouchers = list(profit["vouchers"])
    add_unique(vouchers, old["vouchers"])
    cover = profit["value"] / yearly_debt_payments(conn, amount, yearly_rate, months)
    return result(round(cover, 2), vouchers, profit["note"])


def yearly_cash(conn):
    """Cash the business made in the year, before loan payments, income tax and drawings:
    change in bank balance + loan principal paid + loan interest paid."""
    end = bank_balance(conn)
    start = -opening_balance(conn, BANK_LEDGER)
    paid = loan_paid_this_year(conn)
    total = (end["value"] - start) + paid["principal"]["value"] + paid["interest"]["value"]
    note = ("Bank change plus loan payments. Money still unpaid to suppliers and GST not yet"
            " paid stay in the bank, which makes this look higher than it really is.")
    return result(round(total, 2), end["vouchers"], note)


def monthly_cash(conn):
    """Cash the business made per month: yearly cash / 12."""
    year = yearly_cash(conn)
    return result(round(year["value"] / 12, 2), year["vouchers"], year["note"])


def table_row(label, value, vouchers):
    """One line of a table: a label, a rupee amount and its vouchers."""
    return {"label": label, "value": round(value, 2), "vouchers": vouchers}


def profit_to_cash_table(conn):
    """How the year's cash turns into operating profit:
    cash + unpaid customer invoices - unpaid supplier invoices - GST due + stock increase."""
    cash = yearly_cash(conn)
    customers = customers_owe(conn)
    suppliers = we_owe_suppliers(conn)
    gst = gst_owed(conn)
    rows = []
    rows.append(table_row("Cash from the business in the year", cash["value"], cash["vouchers"]))
    rows.append(table_row("+ Customer invoices not yet paid", customers["value"], customers["vouchers"]))
    rows.append(table_row("- Supplier invoices not yet paid", -suppliers["value"], suppliers["vouchers"]))
    rows.append(table_row("- GST collected but not yet paid", -gst["value"], gst["vouchers"]))
    rows.append(table_row("+ Increase in stock (owner's stock values)", stock_change(conn), []))
    subtotal = 0.0
    for row in rows:
        subtotal = subtotal + row["value"]
    profit = operating_profit(conn)
    # What is left is the 1-paisa rounding inside some vouchers of the file (see load_data.py)
    rows.append(table_row("Rounding in the file (1 paisa in some vouchers)", profit["value"] - subtotal, []))
    return {"rows": rows, "subtotal": round(subtotal, 2), "operating_profit": profit}


def cash_dscr(conn, amount, yearly_rate, months):
    """Same as DSCR but with cash instead of profit: (monthly cash x 12) / yearly debt payments.
    A stricter check, because profit counts sales that customers have not paid yet."""
    cash = monthly_cash(conn)
    cover = cash["value"] * 12 / yearly_debt_payments(conn, amount, yearly_rate, months)
    return result(round(cover, 2), cash["vouchers"], cash["note"])


# %% Facts behind the lender warnings


def capital_account_name(conn):
    """Name(s) on the capital account, e.g. 'Rajesh Mehta' from 'Capital - Rajesh Mehta'."""
    names = []
    for ledger in ledgers_in_group(conn, "Capital Account"):
        names.append(ledger.replace("Capital - ", ""))
    return ", ".join(names)  # joins several names with commas; '' if there are none


def missing_ledgers(conn):
    """Which of income tax, drawings and depreciation have no ledger at all.
    GST ledgers (group 'Duties & Taxes') do not count as income tax."""
    missing = []
    for word in ["tax", "drawing", "depreciation"]:
        sql = "SELECT COUNT(*) FROM ledgers WHERE LOWER(name) LIKE ? AND parent != 'Duties & Taxes'"
        count = conn.execute(sql, ("%" + word + "%",)).fetchone()[0]  # % means 'any text' in LIKE
        if count == 0:
            missing.append(word)
    return missing


def opening_difference(conn):
    """Ledger opening balances + stock opening value. Should be 0.
    Negative means opening debits (assets) are bigger than credits (loans, capital) by that much."""
    ledgers = conn.execute("SELECT SUM(opening_balance) FROM ledgers").fetchone()[0]
    stock = conn.execute("SELECT SUM(opening_value) FROM stock_items").fetchone()[0]
    return round(ledgers + stock, 2)


def purchases_of_item(conn, item):
    """Total bought of one stock item (e.g. 'PC granules'), with the vouchers."""
    sql = (
        "SELECT inventory.amount, inventory.voucher_number FROM inventory"
        " JOIN vouchers ON vouchers.voucher_number = inventory.voucher_number"
        " WHERE vouchers.voucher_type = 'Purchase' AND inventory.item = ?"
    )
    total = 0.0
    vouchers = []
    for row in conn.execute(sql, (item,)):
        total = total + abs(row[0])
        vouchers.append(row[1])
    return result(round(total, 2), vouchers)


# %% Owner's loan check: what is left each month


def old_loan_monthly_average(conn):
    """Average monthly payment on the existing loan over the next 12 months."""
    old = old_loan_next_12_months(conn)
    return result(round(old["value"] / 12, 2), old["vouchers"], old["note"])


def cash_left_each_month(monthly_cash_value, old_loan_monthly, new_emi):
    """Cash left each month after both loans: monthly cash - old loan payment - new EMI.
    Before income tax and the owner's drawings, like monthly cash itself."""
    return round(monthly_cash_value - old_loan_monthly - new_emi, 2)


# %% June and July: facts only, never a reason

DROP_MONTHS = ["2026-06", "2026-07"]  # the two months the lender asked about


def other_months(skip):
    """All 12 months except the ones in the list skip."""
    months = []
    for month in all_months():
        if month not in skip:
            months.append(month)
    return months


def average_monthly_sales(conn, months):
    """Average sales per month over the given months."""
    total = 0.0
    vouchers = []
    for month in months:
        one = sales_in_month(conn, month)
        total = total + one["value"]
        vouchers = vouchers + one["vouchers"]
    return result(round(total / len(months), 2), vouchers)


def sales_bills_per_month(conn):
    """Number of sales bills in each month: dictionary month -> count."""
    counts = {}
    for month in all_months():
        counts[month] = len(sales_in_month(conn, month)["vouchers"])
    return counts


def customer_month_sales(conn):
    """Sales per customer per month: dictionary customer -> (dictionary month -> amount)."""
    sql = (
        "SELECT vouchers.party, vouchers.date, entries.amount FROM entries"
        " JOIN vouchers ON vouchers.voucher_number = entries.voucher_number WHERE entries.ledger = ?"
    )
    table = {}
    for row in conn.execute(sql, (SALES_LEDGER,)):
        customer = row[0]
        month = row[1][0:7]  # 'YYYY-MM'
        if customer not in table:
            table[customer] = {}
        if month not in table[customer]:
            table[customer][month] = 0.0
        table[customer][month] = table[customer][month] + row[2]
    return table


def monthly_average_for(month_amounts, months):
    """Average of a month -> amount dictionary over the given months (a missing month counts as 0)."""
    total = 0.0
    for month in months:
        if month in month_amounts:
            total = total + month_amounts[month]
    return total / len(months)


def customers_in_drop(conn, drop_months):
    """How many customers bought in every drop month, and how many bought less than usual."""
    table = customer_month_sales(conn)
    usual_months = other_months(drop_months)
    bought_every_month = 0
    bought_less = 0
    for customer in table:
        months = table[customer]
        in_all = True
        for month in drop_months:
            if month not in months:
                in_all = False
        if in_all:
            bought_every_month = bought_every_month + 1
        if monthly_average_for(months, drop_months) < monthly_average_for(months, usual_months):
            bought_less = bought_less + 1
    return {"customers": len(table), "bought_every_month": bought_every_month, "bought_less": bought_less}


def items_with_price_change(conn):
    """Products whose selling price (rate) was not the same all year. Empty list = prices never changed."""
    sql = (
        "SELECT inventory.item, MIN(inventory.rate), MAX(inventory.rate) FROM inventory"
        " JOIN vouchers ON vouchers.voucher_number = inventory.voucher_number"
        " WHERE vouchers.voucher_type = 'Sales' GROUP BY inventory.item"
    )
    changed = []
    for row in conn.execute(sql):
        if row[1] != row[2]:  # lowest and highest price differ
            changed.append(row[0])
    return changed


def sales_drop_facts(conn):
    """Everything we can say from the books about June and July. No reasons."""
    bills = sales_bills_per_month(conn)
    usual = other_months(DROP_MONTHS)
    usual_bills = []
    for month in usual:
        usual_bills.append(bills[month])
    return {"june": sales_in_month(conn, "2026-06"), "july": sales_in_month(conn, "2026-07"),
            "august": sales_in_month(conn, "2026-08"),
            "other_months_average": average_monthly_sales(conn, usual),
            "june_bills": bills["2026-06"], "july_bills": bills["2026-07"],
            "other_bills_lowest": min(usual_bills), "other_bills_highest": max(usual_bills),
            "customers": customers_in_drop(conn, DROP_MONTHS),
            "price_changes": items_with_price_change(conn)}


# %% Facts behind the lender's warnings (each says whether the warning applies)


def customers_unpaid_but_supplied(conn):
    """Customers who paid nothing for more than the set days but were still sent new bills."""
    found = []
    for dues in call_first_list(conn):
        days = dues["days_since_last_receipt"]
        not_paying = days is None or days > SETTINGS["overdue_days"]  # None = never paid this year
        if not_paying and len(dues["bills_since_last_receipt"]) > 0:
            found.append({"customer": dues["customer"], "last_receipt_date": dues["last_receipt_date"],
                          "bills_since": len(dues["bills_since_last_receipt"]),
                          "unpaid": dues["unpaid"]["value"], "vouchers": dues["bills_since_last_receipt"]})
    return {"active": len(found) > 0, "customers": found}


def capital_check(conn):
    """Does the applicant's surname appear in the capital account name?"""
    capital = capital_account_name(conn)
    surname = SETTINGS["applicant_name"].split(" ")[-1]  # 'Mr. Kulkarni' -> ['Mr.', 'Kulkarni'] -> 'Kulkarni'
    differs = surname.lower() not in capital.lower()  # lower() so 'KULKARNI' and 'Kulkarni' match
    return {"active": differs, "capital_name": capital, "applicant": SETTINGS["applicant_name"]}


def missing_ledgers_check(conn):
    """Warning facts: which of income tax, drawings and depreciation are missing from the books."""
    missing = missing_ledgers(conn)
    return {"active": len(missing) > 0, "missing": missing}


def opening_check(conn):
    """Warning facts: opening balances that do not add up to zero."""
    difference = opening_difference(conn)
    return {"active": abs(difference) > 0.01, "difference": difference}


def bank_below_zero_check(conn):
    """Warning facts: calendar days below zero, and the lowest balance."""
    below = days_below_zero(conn)
    lowest = lowest_bank_balance(conn)
    return {"active": below["value"] > 0, "days": below["value"], "first_date": below["first_date"],
            "last_date": below["last_date"], "lowest": lowest["value"], "lowest_date": lowest["date"],
            "vouchers": below["vouchers"]}


def pc_granules_check(conn):
    """Warning facts: PC parts are sold, but no PC granules (their raw material) were bought."""
    share = item_share_of_sales(conn, "Switch housing (PC)")
    bought = purchases_of_item(conn, "PC granules")
    return {"active": share["value"] > 0 and bought["value"] == 0, "pc_share": share["value"],
            "pc_granules_bought": bought["value"], "vouchers": share["vouchers"]}


def why_borrow_check(conn):
    """Warning facts: the bank balance is bigger than the loan asked for."""
    bank = bank_balance(conn)
    loan = SETTINGS["new_loan_amount"]
    return {"active": bank["value"] >= loan, "bank": bank["value"], "loan": loan, "vouchers": bank["vouchers"]}


# %% Lender numbers that group several results together


def sales_summary(conn):
    """Total sales, average per month and the 12 months."""
    return {"total": total_sales(conn), "average": average_monthly_sales(conn, all_months()),
            "months": monthly_sales(conn)}


def existing_loan_summary(conn):
    """What is left on the existing loan, the next 12 months, and what was paid this year."""
    return {"left": existing_loan_left(conn), "next_12": old_loan_next_12_months(conn),
            "paid": loan_paid_this_year(conn)}


def top3_summary(conn):
    """The 3 biggest customers with their share of sales, and the 3 together."""
    total = total_sales(conn)["value"]
    customers = []
    for row in top3_customers(conn):
        customers.append({"customer": row["customer"], "sales": row["value"],
                          "share": share_in_percent(row["value"], total), "vouchers": row["vouchers"]})
    return {"share": top3_share(conn), "customers": customers}


def top3_payment(conn):
    """For each of the 3 biggest customers: average days to pay and money unpaid for more than the set days."""
    rows = []
    for row in top3_customers(conn):
        dues = customer_dues(conn, row["customer"])
        rows.append({"customer": row["customer"], "days_to_pay": average_days_to_pay(conn, row["customer"]),
                     "unpaid": dues["unpaid"], "overdue": dues["overdue"]})
    return rows


def unpaid_by_customer(conn):
    """Unpaid bills per customer for the lender: only the unpaid-bill facts, no sales after them."""
    rows = []
    for dues in call_first_list(conn):
        rows.append({"customer": dues["customer"], "unpaid": dues["unpaid"], "overdue": dues["overdue"],
                     "invoice_count": dues["invoice_count"], "oldest_age_days": dues["oldest_age_days"],
                     "last_receipt_date": dues["last_receipt_date"]})
    return rows


def bank_low_summary(conn):
    """Lowest bank balance and the calendar days below zero."""
    return {"lowest": lowest_bank_balance(conn), "below_zero": days_below_zero(conn)}


# %% Everything the screens need, calculated once


def loan_settings():
    """The new loan from SETTINGS as (amount, yearly rate, months)."""
    return (SETTINGS["new_loan_amount"], SETTINGS["new_loan_rate"], SETTINGS["new_loan_months"])


def owner_numbers(conn):
    """Numbers used on the owner screen."""
    amount, rate, months = loan_settings()
    return {"bank": bank_balance(conn), "customers_owe": customers_owe(conn),
            "overdue": overdue_total(conn), "suppliers_owed": we_owe_suppliers(conn),
            "call_list": call_first_list(conn), "monthly_cash": monthly_cash(conn),
            "old_loan_monthly": old_loan_monthly_average(conn),
            "monthly_sales": monthly_sales(conn), "sales_drop": sales_drop_facts(conn),
            "total_sales": total_sales(conn), "operating_profit": operating_profit(conn),
            "existing_loan_left": existing_loan_left(conn),
            "old_loan_next_12": old_loan_next_12_months(conn),
            "new_emi": emi(amount, rate, months), "days_below_zero": days_below_zero(conn),
            "customer_names": ledgers_in_group(conn, "Sundry Debtors")}


def lender_numbers(conn):
    """Extra numbers used on the lender screen (sharing.py decides which ones it may see)."""
    amount, rate, months = loan_settings()
    return {"loan_request": {"amount": amount, "rate": rate, "months": months},
            "dscr": dscr(conn, amount, rate, months), "cash_dscr": cash_dscr(conn, amount, rate, months),
            "profit_to_cash": profit_to_cash_table(conn), "sales": sales_summary(conn),
            "existing_loan": existing_loan_summary(conn), "gst_owed": gst_owed(conn),
            "top3_customers": top3_summary(conn), "top3_payment": top3_payment(conn),
            "unpaid_by_customer": unpaid_by_customer(conn), "bank_low": bank_low_summary(conn),
            "balance_after_dues": balance_after_dues(conn),
            "warn_sunrise": customers_unpaid_but_supplied(conn), "warn_capital": capital_check(conn),
            "warn_missing_ledgers": missing_ledgers_check(conn), "warn_opening": opening_check(conn),
            "warn_bank_below_zero": bank_below_zero_check(conn), "warn_pc_granules": pc_granules_check(conn),
            "warn_why_borrow": why_borrow_check(conn)}


def all_numbers(conn):
    """Calculate every number the owner and lender screens use, in one dictionary.
    The screens only read from this; they never calculate."""
    numbers = owner_numbers(conn)
    extra = lender_numbers(conn)
    for key in extra:  # add the lender numbers to the same dictionary
        numbers[key] = extra[key]
    return numbers


# %% Run this file directly to print the main numbers
if __name__ == "__main__":
    import load_data

    db = load_data.get_connection()
    LOAN = (SETTINGS["new_loan_amount"], SETTINGS["new_loan_rate"], SETTINGS["new_loan_months"])
    print("Total sales:", total_sales(db)["value"])
    print("Customers owe us:", customers_owe(db)["value"])
    print("Overdue:", overdue_total(db)["value"])
    print("Operating profit:", operating_profit(db)["value"])
    print("New EMI:", emi(LOAN[0], LOAN[1], LOAN[2]))
    print("DSCR:", dscr(db, LOAN[0], LOAN[1], LOAN[2])["value"])
    print("Cash DSCR:", cash_dscr(db, LOAN[0], LOAN[1], LOAN[2])["value"])
    print("Monthly cash:", monthly_cash(db)["value"])
    print("Lowest bank:", lowest_bank_balance(db))
    print("Days below zero:", days_below_zero(db)["value"], days_below_zero(db)["first_date"], days_below_zero(db)["last_date"])
    print("GST owed:", gst_owed(db)["value"], " Balance after supplier and GST dues:", balance_after_dues(db)["value"])
    db.close()
