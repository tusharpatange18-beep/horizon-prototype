# tests/test_sharing.py
# Checks the one function that gives the lender data: sharing.lender_view().
# The screen tests (test_app.py) check the same rules on the real lender screen.

# %% Imports
import copy

import pytest

import load_data
import metrics
import sharing

CUSTOMER_NAMES = [
    "Ashoka Auto Components Pvt Ltd", "Bharat Rail Fabrication", "Deccan Engineering Works",
    "Indus Medical Devices", "Kaveri Pumps Pvt Ltd", "Meridian Packaging LLP",
    "Nordwind Appliances India", "Orbit Toys Pvt Ltd", "Prakash Home Products",
    "Sai Krupa Traders", "Sunrise Agro Equipment", "Vimal Electricals",
]

# %% The numbers, calculated once for this file


@pytest.fixture(scope="module")
def numbers():
    conn = load_data.build_database(load_data.XML_PATH, ":memory:")
    result = metrics.all_numbers(conn)
    conn.close()
    return result


def all_except(group):
    """Every group except one."""
    groups = []
    for name in sharing.GROUPS:
        if name != group:
            groups.append(name)
    return groups


# %% The table itself


def test_every_item_has_numbers(numbers):
    # Every item in the table must exist in all_numbers (the owner's reason comes from the screen)
    for key in sharing.NEEDS:
        if key != "owner_reason":
            assert key in numbers, key


def test_needs_use_only_real_groups():
    for key in sharing.NEEDS:
        for group in sharing.NEEDS[key]:
            assert group in sharing.GROUPS, key


def test_agreed_table():
    # The rows we agreed on, written out again so a change to the table is noticed
    assert sorted(sharing.NEEDS["dscr"]) == sorted(["sales", "costs_profit", "existing_loan"])
    assert sorted(sharing.NEEDS["cash_dscr"]) == sorted(["bank_balance", "existing_loan"])
    assert sharing.NEEDS["warn_capital"] == sharing.GROUPS
    assert sharing.NEEDS["warn_opening"] == sharing.GROUPS
    assert sharing.NEEDS["warn_missing_ledgers"] == ["costs_profit"]
    assert sharing.NEEDS["new_emi"] == []


# The whole table, typed out again by hand (not copied from sharing.py), so any change is noticed.
S = "sales"
U = "unpaid_invoices"
L = "existing_loan"
P = "costs_profit"
B = "bank_balance"
ALL_SIX = ["sales", "customer_names", "unpaid_invoices", "existing_loan", "costs_profit", "bank_balance"]
FULL_TABLE = {
    "loan_request": [], "new_emi": [],
    "dscr": [S, P, L], "cash_dscr": [B, L], "profit_to_cash": [S, P, B, L, U],
    "operating_profit": [S, P], "sales": [S], "sales_drop": [S], "owner_reason": [S],
    "existing_loan": [L], "suppliers_owed": [U], "gst_owed": [S, P, B, L, U],
    "top3_customers": [S], "top3_payment": [S, U],
    "customers_owe": [U], "overdue": [U], "unpaid_by_customer": [U],
    "bank": [B], "bank_low": [B], "balance_after_dues": [S, P, B, L, U],
    "warn_sunrise": [U, S], "warn_capital": ALL_SIX, "warn_missing_ledgers": [P],
    "warn_opening": ALL_SIX, "warn_bank_below_zero": [B], "warn_pc_granules": [S, P],
    "warn_why_borrow": [B],
}


def test_full_table():
    assert sorted(sharing.NEEDS.keys()) == sorted(FULL_TABLE.keys())  # no row added or lost
    for key in FULL_TABLE:
        assert sorted(sharing.NEEDS[key]) == sorted(FULL_TABLE[key]), key


def test_gst_and_balance_after_dues_need_all_five(numbers):
    # Step 4 review: with fewer groups a lender could work out a hidden number from these two
    for group in [S, P, B, L, U]:
        shared = []
        for name in sharing.GROUPS:
            if name != group:
                shared.append(name)
        view = sharing.lender_view(numbers, shared, "")
        assert view["items"]["gst_owed"]["shown"] is False, group
        assert view["items"]["balance_after_dues"]["shown"] is False, group


# %% Nothing shared, everything shared


def test_nothing_shared_shows_only_the_application(numbers):
    view = sharing.lender_view(numbers, [], "")
    shown = []
    for key in view["items"]:
        if view["items"][key]["shown"]:
            shown.append(key)
    assert sorted(shown) == ["loan_request", "new_emi"]


def test_everything_shared_shows_everything(numbers):
    view = sharing.lender_view(numbers, sharing.GROUPS, "")
    for key in view["items"]:
        assert view["items"][key]["shown"], key
    assert view["names_hidden"] is False
    assert "Sunrise Agro Equipment" in str(view)


# %% Each switch on its own


def test_each_switch_hides_exactly_its_items(numbers):
    for group in sharing.GROUPS:
        view = sharing.lender_view(numbers, all_except(group), "")
        for key in sharing.NEEDS:
            needs_it = group in sharing.NEEDS[key]
            assert view["items"][key]["shown"] is not needs_it, group + " / " + key
            if needs_it:
                assert group in view["items"][key]["missing"]
                assert "data" not in view["items"][key]  # no hidden data travels with it


def test_hidden_values_not_in_view(numbers):
    # The raw numbers of a hidden group must not appear anywhere in the view
    secrets = {
        "bank_balance": [6690694.35, -1403433.16],
        "existing_loan": [1480000.0, 1420625.0, 252426.0],
        "unpaid_invoices": [10577473.39, 1236267.12, 3512029.28],
        "sales": [65578062.5, 4676652.5, 4751200.0],
        "costs_profit": [12672006.5, 279590.0],
    }
    for group in secrets:
        text = str(sharing.lender_view(numbers, all_except(group), "Test reason"))
        for value in secrets[group]:
            assert repr(value) not in text, group + " leaks " + repr(value)


# %% Customer names


def test_names_hidden_everywhere(numbers):
    reason = "Orders from Sunrise Agro Equipment and Ashoka Auto Components Pvt Ltd fell."
    view = sharing.lender_view(numbers, all_except("customer_names"), reason)
    text = str(view)
    assert view["names_hidden"] is True
    for name in CUSTOMER_NAMES:
        assert name not in text, name
    assert "Customer 11" in text  # Sunrise, 11th in A-Z order
    assert view["items"]["owner_reason"]["data"] == ""  # his text names customers, so nothing is sent


def test_aliases_are_alphabetical():
    aliases = sharing.customer_aliases(CUSTOMER_NAMES)
    assert aliases["Ashoka Auto Components Pvt Ltd"] == "Customer 1"
    assert aliases["Sunrise Agro Equipment"] == "Customer 11"
    assert aliases["Vimal Electricals"] == "Customer 12"


def test_same_customer_same_alias_everywhere(numbers):
    view = sharing.lender_view(numbers, all_except("customer_names"), "")
    top3 = view["items"]["top3_customers"]["data"]["customers"]
    unpaid = view["items"]["unpaid_by_customer"]["data"]
    first_unpaid = unpaid[0]["customer"]  # Sunrise owes the most old money, so it is first
    assert first_unpaid == "Customer 11"
    assert top3[0]["customer"] == "Customer 1"  # Ashoka, the biggest buyer
    assert view["items"]["warn_sunrise"]["data"]["customers"][0]["customer"] == "Customer 11"


# %% Safety


def test_unknown_switch_names_unlock_nothing(numbers):
    view = sharing.lender_view(numbers, ["everything", "all", "SALES"], "")
    assert view["shared"] == []
    assert view["items"]["sales"]["shown"] is False


def test_view_does_not_change_the_numbers(numbers):
    before = copy.deepcopy(numbers)
    sharing.lender_view(numbers, all_except("customer_names"), "")
    assert numbers == before


def test_owner_reason_needs_sales(numbers):
    view = sharing.lender_view(numbers, all_except("sales"), "Secret words")
    assert view["items"]["owner_reason"]["shown"] is False
    assert "Secret words" not in str(view)


# %% The owner's reason: whole-word name check, never rewritten


def test_names_in_reason_finds_whole_first_words_in_any_capitals():
    assert sharing.names_in_reason("sunrise stopped orders", CUSTOMER_NAMES) == ["Sunrise"]
    assert sharing.names_in_reason("SUNRISE and Ashoka's orders fell.", CUSTOMER_NAMES) == ["Ashoka", "Sunrise"]
    assert sharing.names_in_reason("Sunrise-wale stopped", CUSTOMER_NAMES) == ["Sunrise"]


def test_names_in_reason_ignores_parts_of_words():
    assert sharing.names_in_reason("The Sunrisers team, orbital, saint", CUSTOMER_NAMES) == []
    assert sharing.names_in_reason("Agro orders fell", CUSTOMER_NAMES) == []  # only first words are checked


def test_names_in_reason_does_not_catch_hindi_spellings():
    # A known limit, shown to the owner on screen: he must check this himself
    assert sharing.names_in_reason("सनराइज़ ने ऑर्डर बंद किए", CUSTOMER_NAMES) == []


def test_reason_is_sent_only_when_ticked():
    assert sharing.reason_for_lender({"owner_reason": "Text"}) == ""  # tick starts off
    assert sharing.reason_for_lender({"owner_reason": "Text", "send_reason": "yes"}) == ""
    assert sharing.reason_for_lender({"owner_reason": "Text", "send_reason": True}) == "Text"


def test_reason_is_never_rewritten(numbers):
    clean = "Two big buyers *paused* orders; Rs 5 lakh back in August!"
    named = "Sunrise stopped orders"
    names_off = sharing.lender_view(numbers, all_except("customer_names"), clean)
    assert names_off["items"]["owner_reason"]["data"] == clean  # exactly his words
    names_on = sharing.lender_view(numbers, sharing.GROUPS, named)
    assert names_on["items"]["owner_reason"]["data"] == named  # names are shared, so sent as written
    blocked = sharing.lender_view(numbers, all_except("customer_names"), named)
    assert blocked["items"]["owner_reason"]["data"] == ""  # never 'Customer 11 stopped orders'


def test_shared_from_switches():
    state = {"share_sales": True, "share_bank_balance": False, "other": True}
    assert sharing.shared_from_switches(state) == ["sales"]


def test_only_a_real_true_switch_counts():
    # A stray value put in by code ("no", 1, "True") must never unlock data
    state = {"share_sales": "no", "share_bank_balance": 1, "share_costs_profit": "True",
             "share_existing_loan": True}
    assert sharing.shared_from_switches(state) == ["existing_loan"]
