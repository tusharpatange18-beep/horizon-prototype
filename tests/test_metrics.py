# tests/test_metrics.py
# Checks every expected number from our project prompt (CLAUDE_CODE_PROMPT.md), within Rs 2,
# plus the facts behind the warnings. The challenge brief (PDF) gives no numbers; these are ours.
# Never change an expected value here to make a test pass.

# %% Imports
import sqlite3

import pytest

import load_data
import metrics

S = metrics.SETTINGS  # short name for the settings block
AMOUNT = S["new_loan_amount"]
RATE = S["new_loan_rate"]
MONTHS = S["new_loan_months"]

# %% One database for all tests in this file


@pytest.fixture(scope="module")
def conn(tmp_path_factory):
    """Build a fresh database in a temporary folder, shared by every test in this file."""
    db_path = tmp_path_factory.mktemp("db") / "test.db"  # pytest gives us an empty temp folder
    connection = load_data.build_database(load_data.XML_PATH, str(db_path))
    yield connection  # the tests run at this point
    connection.close()  # runs after the last test


def close_to(actual, expected):
    """True if two rupee amounts are within Rs 2 of each other."""
    return abs(actual - expected) <= 2


def has_no_repeats(items):
    """True if no item appears twice in the list."""
    seen = []
    for item in items:
        if item in seen:
            return False
        seen.append(item)
    return True


# %% The expected results table from our project prompt


def test_total_sales(conn):
    assert close_to(metrics.total_sales(conn)["value"], 65578062.50)


def test_june_sales(conn):
    assert close_to(metrics.sales_in_month(conn, "2026-06")["value"], 4676652.50)


def test_july_sales(conn):
    assert close_to(metrics.sales_in_month(conn, "2026-07")["value"], 4751200.00)


def test_customers_owe_us(conn):
    assert close_to(metrics.customers_owe(conn)["value"], 10577473.39)


def test_we_owe_suppliers(conn):
    assert close_to(metrics.we_owe_suppliers(conn)["value"], 3512029.28)


def test_overdue(conn):
    assert close_to(metrics.overdue_total(conn)["value"], 1236267.12)


def test_sunrise_agro(conn):
    dues = metrics.customer_dues(conn, "Sunrise Agro Equipment")
    assert close_to(dues["unpaid"]["value"], 2106569.04)
    assert dues["invoice_count"] == 8
    assert dues["last_receipt_date"] == "2026-09-01"


def test_existing_loan_left(conn):
    assert close_to(metrics.existing_loan_left(conn)["value"], 1480000.00)


def test_bank_balance(conn):
    assert close_to(metrics.bank_balance(conn)["value"], 6690694.35)


def test_top3_share(conn):
    assert metrics.top3_share(conn)["value"] == 47.9


def test_operating_profit(conn):
    assert close_to(metrics.operating_profit(conn)["value"], 12672006.50)


def test_new_emi():
    assert close_to(metrics.emi(AMOUNT, RATE, MONTHS), 98966.73)


def test_old_loan_next_12_months(conn):
    assert close_to(metrics.old_loan_next_12_months(conn)["value"], 1420625.00)


def test_dscr(conn):
    assert metrics.dscr(conn, AMOUNT, RATE, MONTHS)["value"] == 4.86


# %% Other numbers that will be shown on screen (values checked by an independent recalculation)


def test_monthly_cash(conn):
    # (42,40,694.35 bank change + 13,20,000 principal + 2,52,426 interest) / 12
    assert close_to(metrics.monthly_cash(conn)["value"], 484426.70)


def test_cash_dscr(conn):
    # 4,84,426.70 x 12 / (14,20,625 + 12 x 98,966.73)
    assert metrics.cash_dscr(conn, AMOUNT, RATE, MONTHS)["value"] == 2.23


def test_stock_change(conn):
    assert close_to(metrics.stock_change(conn), 279590.00)


def test_loan_paid_this_year(conn):
    paid = metrics.loan_paid_this_year(conn)
    assert close_to(paid["principal"]["value"], 1320000.00)
    assert close_to(paid["interest"]["value"], 252426.00)


def test_sunrise_overdue_and_oldest(conn):
    dues = metrics.customer_dues(conn, "Sunrise Agro Equipment")
    assert close_to(dues["overdue"]["value"], 1026727.44)
    assert dues["oldest_age_days"] == 115


def test_top3_names(conn):
    names = []
    for row in metrics.top3_customers(conn):
        names.append(row["customer"])
    assert names == ["Ashoka Auto Components Pvt Ltd", "Deccan Engineering Works", "Meridian Packaging LLP"]


def test_gst_owed_and_balance_after_dues(conn):
    assert close_to(metrics.gst_owed(conn)["value"], 486148.08)
    # 66,90,694.35 - 35,12,029.28 - 4,86,148.08
    after = metrics.balance_after_dues(conn)
    assert close_to(after["value"], 2692516.99)
    # customers still owe is kept next to it, so it is never read as spare money
    assert close_to(after["customers_owe"]["value"], 10577473.39)


def test_emi_other_values():
    assert close_to(metrics.emi(1000000, 12, 12), 88848.79)  # Rs 10 lakh, 12%, 1 year
    assert metrics.emi(120000, 0, 12) == 10000  # no interest: equal parts, no crash


def test_average_days_to_pay(conn):
    days = metrics.average_days_to_pay(conn, "Sunrise Agro Equipment")
    assert days["value"] is not None
    assert days["value"] > 0
    assert days["value"] < 120
    # A customer who never had an invoice paid gives None, not a crash
    assert metrics.average_days_to_pay(conn, "Nobody")["value"] is None


# %% The 60-day cut-off itself


def test_overdue_cut_off():
    # "More than 60 days": 60 days old is not overdue, 61 days old is.
    assert metrics.is_overdue(60) is False
    assert metrics.is_overdue(61) is True


def test_overdue_invoices_are_exactly_these(conn):
    vouchers = metrics.overdue_total(conn)["vouchers"]
    expected = ["SGP/2608/0186", "SGP/2608/0187", "SGP/2608/0188", "SGP/2609/0208", "SGP/2609/0209"]
    assert sorted(vouchers) == sorted(expected)


# %% Cross-checks: two different ways to get the same number must agree


def test_debtors_two_ways(conn):
    # Unpaid invoices must equal the debtor ledger balances (debit = negative, so flip)
    by_ledgers = -metrics.group_balance(conn, "Sundry Debtors")
    assert close_to(metrics.customers_owe(conn)["value"], by_ledgers)


def test_creditors_two_ways(conn):
    by_ledgers = metrics.group_balance(conn, "Sundry Creditors")
    assert close_to(metrics.we_owe_suppliers(conn)["value"], by_ledgers)


def test_months_add_up_to_year(conn):
    total = 0.0
    for month in metrics.monthly_sales(conn):
        total = total + month["value"]
    assert len(metrics.monthly_sales(conn)) == 12
    assert close_to(total, metrics.total_sales(conn)["value"])


# %% Every number carries its source vouchers, with no repeats


def test_numbers_have_vouchers(conn):
    assert len(metrics.total_sales(conn)["vouchers"]) == 264
    assert "SGP/2512/0012" in metrics.total_sales(conn)["vouchers"]
    # 42 invoices are never paid in the file: 34 to customers and 8 from suppliers
    assert len(metrics.customers_owe(conn)["vouchers"]) == 34
    assert len(metrics.we_owe_suppliers(conn)["vouchers"]) == 8


def test_voucher_lists_have_no_repeats(conn):
    lists = [
        metrics.operating_profit(conn)["vouchers"],
        metrics.dscr(conn, AMOUNT, RATE, MONTHS)["vouchers"],
        metrics.bank_balance(conn)["vouchers"],
        metrics.top3_share(conn)["vouchers"],
        metrics.balance_after_dues(conn)["vouchers"],
    ]
    for one_list in lists:
        assert has_no_repeats(one_list)


def test_master_data_is_noted(conn):
    # Numbers that also use opening balances or stock values must say so
    assert "opening" in metrics.bank_balance(conn)["note"]
    assert "opening" in metrics.existing_loan_left(conn)["note"]
    assert "stock" in metrics.operating_profit(conn)["note"]


# %% Facts behind the lender warnings


def test_sunrise_still_supplied(conn):
    # Paid nothing since its last receipt, but 6 more sales invoices after that date
    last_date, last_voucher = metrics.last_receipt(conn, "Sunrise Agro Equipment")
    later = metrics.sales_after(conn, "Sunrise Agro Equipment", last_date)
    assert last_voucher == "RC-0165"
    assert len(later) == 6


def test_capital_account_name(conn):
    assert metrics.capital_account_name(conn) == "Rajesh Mehta"


def test_missing_ledgers(conn):
    assert metrics.missing_ledgers(conn) == ["tax", "drawing", "depreciation"]


def test_missing_ledgers_finds_a_ledger_when_there_is_one():
    # A tiny database with a depreciation ledger: depreciation must NOT be reported missing
    small = sqlite3.connect(":memory:")  # a database that lives only in memory
    small.execute("CREATE TABLE ledgers (name TEXT, parent TEXT, opening_balance REAL)")
    small.execute("INSERT INTO ledgers VALUES ('Depreciation', 'Indirect Expenses', 0)")
    small.execute("INSERT INTO ledgers VALUES ('Output CGST 9%', 'Duties & Taxes', 0)")
    assert metrics.missing_ledgers(small) == ["tax", "drawing"]  # GST does not count as income tax
    small.close()


def test_opening_difference(conn):
    # Our prompt: opening balances differ by Rs 16,58,600. The sign shows debits (assets) are bigger.
    assert close_to(metrics.opening_difference(conn), -1658600.00)


def test_lowest_bank_balance(conn):
    lowest = metrics.lowest_bank_balance(conn)
    assert close_to(lowest["value"], -1403433.16)
    assert lowest["date"] == "2026-01-20"


def test_days_below_zero(conn):
    # Calendar days, counted at the end of each day (a day with no entries keeps the day before's balance)
    below = metrics.days_below_zero(conn)
    assert below["value"] == 39
    assert below["first_date"] == "2026-01-07"
    assert below["last_date"] == "2026-03-27"  # 26 and 27 Mar have no entries but stay below zero


def test_no_pc_granules_bought(conn):
    assert metrics.purchases_of_item(conn, "PC granules")["value"] == 0
    assert metrics.item_share_of_sales(conn, "Switch housing (PC)")["value"] == 28.4


def test_call_first_order(conn):
    # Sunrise has the most overdue money, Bharat Rail the only other overdue invoice
    order = metrics.call_first_list(conn)
    assert order[0]["customer"] == "Sunrise Agro Equipment"
    assert order[1]["customer"] == "Bharat Rail Fabrication"
    assert len(order) == 11  # Sai Krupa Traders owes nothing, so 11 of 12 customers


# %% Profit-to-cash table (lender screen)


def test_profit_to_cash_table_adds_up(conn):
    # cash + unpaid customer invoices - unpaid supplier invoices - GST due + stock increase
    # must equal operating profit within Rs 2
    table = metrics.profit_to_cash_table(conn)
    profit = table["operating_profit"]["value"]
    assert close_to(table["subtotal"], profit)
    assert close_to(table["subtotal"], 12672006.50)


def test_profit_to_cash_table_lines(conn):
    rows = metrics.profit_to_cash_table(conn)["rows"]
    assert close_to(rows[0]["value"], 5813120.35)  # yearly cash
    assert close_to(rows[1]["value"], 10577473.39)  # customers owe
    assert close_to(rows[2]["value"], -3512029.28)  # we owe suppliers
    assert close_to(rows[3]["value"], -486148.08)  # GST due
    assert close_to(rows[4]["value"], 279590.00)  # stock increase


def test_profit_to_cash_rounding_line_is_the_file_rounding(conn):
    # The last line must equal the 1-paisa roundings found when loading (16 vouchers, Rs 0.12 net)
    rows = metrics.profit_to_cash_table(conn)["rows"]
    file_rounding = 0.0
    for problem in load_data.unbalanced_vouchers(conn, 0.0):
        file_rounding = file_rounding + problem[1]
    assert abs(rows[-1]["value"] - round(file_rounding, 2)) < 0.005
    # and every line together gives operating profit exactly
    total = 0.0
    for row in rows:
        total = total + row["value"]
    assert abs(total - 12672006.50) < 0.005


# %% Owner screen numbers


def test_old_loan_monthly_average(conn):
    assert close_to(metrics.old_loan_monthly_average(conn)["value"], 1420625.00 / 12)


def test_cash_left_each_month(conn):
    # 4,84,426.70 - 1,18,385.42 - 98,966.73
    left = metrics.cash_left_each_month(484426.70, 118385.42, 98966.73)
    assert close_to(left, 267074.55)


def test_payment_facts(conn):
    sunrise = metrics.customer_dues(conn, "Sunrise Agro Equipment")
    assert sunrise["days_since_last_receipt"] == 90  # 1 Sep to 30 Nov
    assert len(sunrise["bills_since_last_receipt"]) == 6


# %% June and July facts


def test_sales_drop_facts(conn):
    facts = metrics.sales_drop_facts(conn)
    assert close_to(facts["june"]["value"], 4676652.50)
    assert close_to(facts["july"]["value"], 4751200.00)
    # The 10 other months average: (total - June - July) / 10
    assert close_to(facts["other_months_average"]["value"], (65578062.50 - 4676652.50 - 4751200.00) / 10)
    assert facts["june_bills"] == 22 and facts["july_bills"] == 22
    assert facts["other_bills_lowest"] == 22 and facts["other_bills_highest"] == 22
    assert facts["customers"] == {"customers": 12, "bought_every_month": 12, "bought_less": 12}
    assert facts["price_changes"] == []


def test_all_numbers_has_everything(conn):
    numbers = metrics.all_numbers(conn)
    assert close_to(numbers["bank"]["value"], 6690694.35)
    assert close_to(numbers["new_emi"], 98966.73)
    assert numbers["dscr"]["value"] == 4.86
    assert numbers["cash_dscr"]["value"] == 2.23
