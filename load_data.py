# load_data.py
# Reads the Tally XML export and saves it into a small SQLite database.
# Sign rule from Tally: a negative amount is a debit, a positive amount is a credit.

# %% Imports and file paths
import os
import sqlite3
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))  # folder this file is in
XML_PATH = os.path.join(HERE, "data", "shree_ganesh_polymers_tally.xml")
DB_PATH = os.path.join(HERE, "horizon.db")  # database file we create

# %% Small helpers that turn XML text into Python values


def read_text(element, tag):
    """Return the text inside <tag>, without spaces around it. Empty string if missing."""
    text = element.findtext(tag)  # None if the tag is not there
    if text is None:
        return ""
    return text.strip()


def to_amount(text):
    """Turn '-219848.16' into the number -219848.16. Empty text becomes 0."""
    if text == "":
        return 0.0
    return float(text)


def to_date(text):
    """Turn Tally's '20251203' into '2025-12-03' so dates sort correctly in SQLite."""
    return text[0:4] + "-" + text[4:6] + "-" + text[6:8]


def first_number(text):
    """Turn ' 7763 Nos' or '24.00/Nos' into 7763.0 or 24.0 (the number before the unit)."""
    text = text.strip()
    number = ""
    for letter in text:  # keep reading until we hit a letter that is not part of a number
        if letter.isdigit() or letter == "." or letter == "-":
            number = number + letter
        else:
            break
    return to_amount(number)


# %% Create the tables


def create_tables(conn):
    """Delete old tables (if any) and create empty ones."""
    names = ["ledgers", "stock_items", "vouchers", "entries", "bills", "inventory"]
    for name in names:
        conn.execute("DROP TABLE IF EXISTS " + name)
    create_master_tables(conn)
    create_voucher_tables(conn)


def create_master_tables(conn):
    """Tables for the masters: ledgers and stock items."""
    # One row per ledger (account) with its group and opening balance
    conn.execute("CREATE TABLE ledgers (name TEXT, parent TEXT, opening_balance REAL)")
    # One row per stock item with opening and closing quantity and value
    conn.execute(
        "CREATE TABLE stock_items (name TEXT, unit TEXT, opening_qty REAL,"
        " opening_value REAL, closing_qty REAL, closing_value REAL)"
    )


def create_voucher_tables(conn):
    """Tables for the vouchers and everything inside them."""
    # One row per voucher (sale, purchase, receipt, payment)
    conn.execute(
        "CREATE TABLE vouchers (voucher_number TEXT, voucher_type TEXT,"
        " date TEXT, party TEXT, narration TEXT)"
    )
    # One row per ledger line inside a voucher. All lines of a voucher add up to zero.
    conn.execute("CREATE TABLE entries (voucher_number TEXT, ledger TEXT, amount REAL)")
    # Invoice links: 'New Ref' opens an invoice, 'Agst Ref' pays it
    conn.execute(
        "CREATE TABLE bills (voucher_number TEXT, ledger TEXT, bill_name TEXT,"
        " bill_type TEXT, amount REAL)"
    )
    # Items sold or bought, with quantity, rate and amount
    conn.execute(
        "CREATE TABLE inventory (voucher_number TEXT, item TEXT, qty REAL,"
        " rate REAL, amount REAL)"
    )


# %% Load the masters (ledgers and stock items)


def load_ledgers(root, conn):
    """Save every <LEDGER> master. Returns how many were saved."""
    count = 0
    for ledger in root.iter("LEDGER"):
        name = ledger.get("NAME")  # ledger name is an attribute
        parent = read_text(ledger, "PARENT")  # group, e.g. Sundry Debtors
        opening = to_amount(read_text(ledger, "OPENINGBALANCE"))
        conn.execute("INSERT INTO ledgers VALUES (?, ?, ?)", (name, parent, opening))
        count = count + 1
    return count


def load_stock_items(root, conn):
    """Save every <STOCKITEM> master. Returns how many were saved."""
    count = 0
    for item in root.iter("STOCKITEM"):
        name = item.get("NAME")
        unit = read_text(item, "BASEUNITS")
        opening_qty = first_number(read_text(item, "OPENINGBALANCE"))
        opening_value = to_amount(read_text(item, "OPENINGVALUE"))
        closing_qty = first_number(read_text(item, "CLOSINGBALANCE"))
        closing_value = to_amount(read_text(item, "CLOSINGVALUE"))
        row = (name, unit, opening_qty, opening_value, closing_qty, closing_value)
        conn.execute("INSERT INTO stock_items VALUES (?, ?, ?, ?, ?, ?)", row)
        count = count + 1
    return count


# %% Load one voucher


def load_entry(voucher_number, entry, conn):
    """Save one ledger line, and any invoice links (BILLALLOCATIONS) inside it."""
    ledger = read_text(entry, "LEDGERNAME")
    amount = to_amount(read_text(entry, "AMOUNT"))
    conn.execute("INSERT INTO entries VALUES (?, ?, ?)", (voucher_number, ledger, amount))
    for bill in entry.findall("BILLALLOCATIONS.LIST"):
        bill_name = read_text(bill, "NAME")  # the invoice number
        bill_type = read_text(bill, "BILLTYPE")  # 'New Ref' or 'Agst Ref'
        bill_amount = to_amount(read_text(bill, "AMOUNT"))
        row = (voucher_number, ledger, bill_name, bill_type, bill_amount)
        conn.execute("INSERT INTO bills VALUES (?, ?, ?, ?, ?)", row)


def load_inventory(voucher_number, item_entry, conn):
    """Save one stock line. For sales, also save the sales amount it posts to a ledger."""
    item = read_text(item_entry, "STOCKITEMNAME")
    qty = first_number(read_text(item_entry, "ACTUALQTY"))
    rate = first_number(read_text(item_entry, "RATE"))
    amount = to_amount(read_text(item_entry, "AMOUNT"))
    conn.execute("INSERT INTO inventory VALUES (?, ?, ?, ?, ?)", (voucher_number, item, qty, rate, amount))
    # In sales vouchers the sales ledger amount sits here, not in LEDGERENTRIES.LIST.
    # Purchase vouchers in this file have no ACCOUNTINGALLOCATIONS. If a voucher ever had both,
    # its lines would not add up to zero, and unbalanced_vouchers() would catch it.
    for allocation in item_entry.findall("ACCOUNTINGALLOCATIONS.LIST"):
        load_entry(voucher_number, allocation, conn)


def load_voucher(voucher, conn):
    """Save one <VOUCHER> with all its ledger lines, invoice links and stock lines."""
    number = read_text(voucher, "VOUCHERNUMBER")
    kind = voucher.get("VCHTYPE")  # Sales, Purchase, Receipt or Payment
    date = to_date(read_text(voucher, "DATE"))
    party = read_text(voucher, "PARTYLEDGERNAME")  # customer or supplier, may be empty
    narration = read_text(voucher, "NARRATION")
    conn.execute("INSERT INTO vouchers VALUES (?, ?, ?, ?, ?)", (number, kind, date, party, narration))
    # Payment, receipt and purchase vouchers use ALLLEDGERENTRIES.LIST.
    # Sales vouchers use LEDGERENTRIES.LIST. We read both in every voucher.
    for entry in voucher.findall("ALLLEDGERENTRIES.LIST"):
        load_entry(number, entry, conn)
    for entry in voucher.findall("LEDGERENTRIES.LIST"):
        load_entry(number, entry, conn)
    for item_entry in voucher.findall("ALLINVENTORYENTRIES.LIST"):
        load_inventory(number, item_entry, conn)


# %% Checks after loading


def count_vouchers(conn):
    """How many vouchers are in the database."""
    row = conn.execute("SELECT COUNT(*) FROM vouchers").fetchone()
    return row[0]


def duplicate_voucher_numbers(conn):
    """Voucher numbers used more than once. Must be empty: every table is joined on voucher number."""
    sql = "SELECT voucher_number FROM vouchers GROUP BY voucher_number HAVING COUNT(*) > 1"
    duplicates = []
    for row in conn.execute(sql):
        duplicates.append(row[0])
    return duplicates


def unbalanced_vouchers(conn, tolerance):
    """Return (voucher_number, total) for every voucher whose lines do not add up to zero.
    tolerance is the largest difference we accept (for paise rounding)."""
    sql = "SELECT voucher_number, SUM(amount) FROM entries GROUP BY voucher_number"
    problems = []
    for row in conn.execute(sql).fetchall():
        total = round(row[1], 2)  # round to paise to remove tiny float noise
        if abs(total) > tolerance:
            problems.append((row[0], total))
    return problems


# %% Main: build the whole database


def build_database(xml_path=XML_PATH, db_path=DB_PATH):
    """Read the XML file and write every table into the SQLite file. Returns the open connection."""
    root = ET.parse(xml_path).getroot()  # whole XML file as a tree
    conn = sqlite3.connect(db_path)
    create_tables(conn)
    load_ledgers(root, conn)
    load_stock_items(root, conn)
    for voucher in root.iter("VOUCHER"):
        load_voucher(voucher, conn)
    conn.commit()  # save to disk
    return conn


def get_connection(db_path=DB_PATH):
    """Build the database fresh from the XML and open it.
    We rebuild every time (it takes under a second), so an old or half-written file is never used."""
    build_database(XML_PATH, db_path).close()
    return sqlite3.connect(db_path)


# %% Run this file directly to build the database and print the checks
if __name__ == "__main__":
    connection = build_database()
    print("Vouchers loaded:", count_vouchers(connection))
    print("Voucher numbers used twice:", duplicate_voucher_numbers(connection))
    print("Vouchers not adding to zero (exact):", unbalanced_vouchers(connection, 0.0))
    print("Vouchers off by more than Rs 0.01:", unbalanced_vouchers(connection, 0.01))
    connection.close()
