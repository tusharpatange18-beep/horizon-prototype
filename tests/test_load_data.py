# tests/test_load_data.py
# Checks that load_data.py reads the Tally XML correctly.
# Run from the project folder with:  python -m pytest

# %% Imports
import pytest

import load_data

# %% One database for all tests in this file


@pytest.fixture(scope="module")
def conn(tmp_path_factory):
    """Build a fresh database in a temporary folder, so the tests never touch horizon.db."""
    db_path = tmp_path_factory.mktemp("db") / "test.db"
    connection = load_data.build_database(load_data.XML_PATH, str(db_path))
    yield connection  # the tests run here
    connection.close()


def one_value(conn, sql):
    """Run a query that returns a single number and give back that number."""
    return conn.execute(sql).fetchone()[0]


# %% Voucher checks


def test_761_vouchers(conn):
    assert load_data.count_vouchers(conn) == 761


def test_voucher_types(conn):
    # Count of each voucher type, read from the XML file
    expected = {"Sales": 264, "Receipt": 230, "Payment": 171, "Purchase": 96}
    for kind in expected:
        sql = "SELECT COUNT(*) FROM vouchers WHERE voucher_type = '" + kind + "'"
        assert one_value(conn, sql) == expected[kind]


def test_every_voucher_adds_up_to_zero(conn):
    # 16 vouchers are off by exactly Rs 0.01 (GST rounding in the file itself).
    # We accept up to 1 paisa; anything bigger is a reading mistake.
    assert load_data.unbalanced_vouchers(conn, 0.01) == []


def test_rounding_vouchers_are_known(conn):
    # Make sure the 1-paisa differences stay exactly the 16 we found, no new ones.
    assert len(load_data.unbalanced_vouchers(conn, 0.0)) == 16


# %% Master checks


def test_masters(conn):
    assert one_value(conn, "SELECT COUNT(*) FROM ledgers") == 34
    assert one_value(conn, "SELECT COUNT(*) FROM stock_items") == 11


def test_opening_balances_do_not_tally(conn):
    # Ledger openings + stock openings should be zero; the file is off by Rs 16,58,600.
    ledgers = one_value(conn, "SELECT SUM(opening_balance) FROM ledgers")
    stock = one_value(conn, "SELECT SUM(opening_value) FROM stock_items")
    assert abs((ledgers + stock) - (-1658600.00)) < 0.01


# %% Sales are read from ACCOUNTINGALLOCATIONS (inside inventory lines)


def test_total_sales(conn):
    sql = "SELECT SUM(amount) FROM entries WHERE ledger = 'Sales - Moulded Parts'"
    assert abs(one_value(conn, sql) - 65578062.50) <= 2


def test_every_sale_has_one_sales_line(conn):
    # Each of the 264 sales vouchers must have exactly one sales-ledger line
    sql = "SELECT COUNT(*) FROM entries WHERE ledger = 'Sales - Moulded Parts'"
    assert one_value(conn, sql) == 264


# %% Invoice links


def test_bill_types(conn):
    sql = "SELECT COUNT(*) FROM bills WHERE bill_type = "
    assert one_value(conn, sql + "'New Ref'") == 360
    assert one_value(conn, sql + "'Agst Ref'") == 318


# %% Things every join depends on


def test_voucher_numbers_are_unique(conn):
    assert load_data.duplicate_voucher_numbers(conn) == []


def test_building_twice_gives_same_result(tmp_path):
    # Building into the same file twice must not double the rows
    db_path = str(tmp_path / "twice.db")
    load_data.build_database(load_data.XML_PATH, db_path).close()
    connection = load_data.build_database(load_data.XML_PATH, db_path)
    assert load_data.count_vouchers(connection) == 761
    connection.close()
