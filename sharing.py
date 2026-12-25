# sharing.py
# Decides what the lender may see. ALL lender data, including the AI assistant's data, comes
# through one function: lender_view(). The lender screen never reads the full numbers.
# Rule: a number or warning is shown only if every group used to calculate it is shared.

import re  # standard library: finds whole words in a text, ignoring capitals

import words  # only for the English names of the groups

# %% The six groups the owner can share (each is one switch on the owner screen)
GROUPS = [
    "sales",
    "customer_names",
    "unpaid_invoices",
    "existing_loan",
    "costs_profit",
    "bank_balance",
]

# Short names used in this table
S = "sales"
U = "unpaid_invoices"
L = "existing_loan"
P = "costs_profit"
B = "bank_balance"
ALL_SIX = list(GROUPS)  # a copy of the list above

# %% Which groups each lender item needs (the table agreed in step 4)
# Customer names are not listed here: they decide only HOW customers are named (real name or
# 'Customer 1'), except for warnings that need all six groups.
NEEDS = {
    "loan_request": [],  # from the loan application, not from the books
    "new_emi": [],  # worked out from the loan application only
    "dscr": [S, P, L],  # operating profit / (old loan + new EMI)
    "cash_dscr": [B, L],  # yearly cash / (old loan + new EMI)
    "profit_to_cash": [S, P, B, L, U],  # shown only as a whole table
    "operating_profit": [S, P],
    "sales": [S],  # total, average per month, 12 months
    "sales_drop": [S],  # June and July facts
    "owner_reason": [S],  # the owner's own words, not checked
    "existing_loan": [L],  # left, next 12 months, paid this year
    "suppliers_owed": [U],
    # GST due and the balance after dues need the same five groups as the profit-to-cash table.
    # Reason (step 4 review): profit = cash + customers owe - suppliers owed - GST + stock change.
    # If GST were shown with fewer groups, a lender could solve that line for a hidden number,
    # e.g. with unpaid bills off: customers owe - suppliers owed, to the paisa.
    "gst_owed": [S, P, B, L, U],
    "top3_customers": [S],
    "top3_payment": [S, U],  # sales to know who the top 3 are, unpaid bills for how they pay
    "customers_owe": [U],
    "overdue": [U],
    "unpaid_by_customer": [U],
    "bank": [B],
    "bank_low": [B],  # lowest balance and days below zero
    "balance_after_dues": [S, P, B, L, U],  # same reason: GST = bank - suppliers - this balance
    "warn_sunrise": [U, S],
    "warn_capital": ALL_SIX,  # capital account is in no group, so it needs everything shared
    "warn_missing_ledgers": [P],
    "warn_opening": ALL_SIX,  # opening balances are in no group, so they need everything shared
    "warn_bank_below_zero": [B],
    "warn_pc_granules": [S, P],
    "warn_why_borrow": [B],
}

# %% Customer names


def customer_aliases(names):
    """{'Ashoka Auto...': 'Customer 1', ...} numbered in A-Z order of the real names,
    so the numbers reveal nothing about sales or money."""
    aliases = {}
    number = 1
    for name in sorted(names):  # sorted() gives A-Z order
        aliases[name] = "Customer " + str(number)
        number = number + 1
    return aliases


def hide_names(value, aliases):
    """Make a copy of value (a dictionary, list, text or number) with every customer name
    swapped for its alias. It calls itself for each item inside a dictionary or list.
    Making a copy also means the original numbers are never changed."""
    if isinstance(value, dict):  # a dictionary: copy each value the same way
        copy = {}
        for key in value:
            copy[key] = hide_names(value[key], aliases)
        return copy
    if isinstance(value, list):  # a list: copy each item the same way
        copy = []
        for item in value:
            copy.append(hide_names(item, aliases))
        return copy
    if isinstance(value, str) and value in aliases:  # text that is exactly a customer name
        return aliases[value]
    return value  # numbers and other text stay as they are


# %% The owner's reason: sent only when he ticks it, and never rewritten (see DECISIONS.md)


def first_words(names):
    """['Sunrise Agro Equipment', ...] -> ['Sunrise', ...]: the first word of each customer name."""
    words_found = []
    for name in names:
        words_found.append(name.split(" ")[0])
    return words_found


def names_in_reason(reason, names):
    """The customers' first words that appear in the reason as whole words, in any capitals.
    \b means 'edge of a word', so 'Sunrise' is found in 'sunrise,' but not in 'Sunrisers'."""
    found = []
    for word in first_words(names):
        pattern = r"\b" + re.escape(word) + r"\b"  # re.escape: read the name as plain letters
        if re.search(pattern, reason, re.IGNORECASE) is not None:  # IGNORECASE: any capitals
            found.append(word)
    return found


def reason_for_lender(session_state):
    """The owner's reason, but only if he ticked 'Send my reason to the lender' (a real True)."""
    if session_state.get("send_reason", False) is True:
        return session_state.get("owner_reason", "")
    return ""  # not ticked: nothing is sent


def reason_to_show(reason, names, names_hidden):
    """His exact words, or nothing. We never change his words: when names are hidden and the
    text names a customer, nothing is sent until he removes the name himself."""
    if names_hidden and len(names_in_reason(reason, names)) > 0:
        return ""
    return reason


# %% The one function that gives the lender data


def missing_groups(needed, shared):
    """The groups in needed that are not in shared."""
    missing = []
    for group in needed:
        if group not in shared:
            missing.append(group)
    return missing


def clean_shared(shared):
    """Keep only real group names, so nothing unexpected from the screen can unlock data."""
    clean = []
    for group in shared:
        if group in GROUPS and group not in clean:
            clean.append(group)
    return clean


def lender_view(numbers, shared, owner_reason):
    """Everything the lender may see, given the groups the owner has shared.
    Each item is {"shown": True, "data": ...} or {"shown": False, "missing": [groups]}."""
    shared = clean_shared(shared)
    aliases = {}  # empty = real names are shown
    if "customer_names" not in shared:
        aliases = customer_aliases(numbers["customer_names"])
    view = {"shared": shared, "names_hidden": len(aliases) > 0, "items": {}}
    for key in NEEDS:
        missing = missing_groups(NEEDS[key], shared)
        if len(missing) > 0:
            view["items"][key] = {"shown": False, "missing": missing}
        elif key == "owner_reason":
            text = reason_to_show(owner_reason, numbers["customer_names"], len(aliases) > 0)
            view["items"][key] = {"shown": True, "data": text}
        else:
            view["items"][key] = {"shown": True, "data": hide_names(numbers[key], aliases)}
    return view


def item_is_sent(view, key):
    """True if the lender gets this item. The reason counts only when there is text to send."""
    if not view["items"][key]["shown"]:
        return False
    if key == "owner_reason":
        return view["items"][key]["data"].strip() != ""  # empty = not ticked, blocked or not written
    return True


def shared_from_switches(session_state):
    """The groups whose switch is on, read from the owner's switches (share_sales, ...)."""
    shared = []
    for group in GROUPS:
        # 'is True' and not just 'if value': only a real switch value True counts as shared,
        # so a stray value such as "no" or 1 put in by code can never unlock data
        if session_state.get("share_" + group, False) is True:
            shared.append(group)
    return shared


# %% What the lender should ask the owner for (built only from the lender's view)
# Used by the lender screen and by the AI assistant, so both give the same list.

WARNING_KEYS = ["warn_sunrise", "warn_capital", "warn_missing_ledgers", "warn_opening",
                "warn_bank_below_zero", "warn_pc_granules", "warn_why_borrow"]


def group_names(groups):
    """['bank_balance', 'sales'] -> 'Bank balance, Sales'."""
    names = []
    for group in groups:
        names.append(words.say("group_" + group, "en"))
    return ", ".join(names)


ASKS = {
    "warn_sunrise": "Statement of account and recovery plan for the customers named under Warnings, and why bills continued.",
    "warn_capital": "Proof of ownership (partnership deed or proprietorship papers) explaining the capital account name.",
    "warn_missing_ledgers": "Income tax returns, a record of owner's drawings, and a fixed-asset and depreciation schedule.",
    "warn_opening": "The opening balance sheet on 1 Dec 2025 and an explanation of the difference.",
    "warn_bank_below_zero": "Bank statements for Jan to Mar 2026 and details of any overdraft or cash-credit limit.",
    "warn_pc_granules": "Purchase records for PC granules, or where the PC raw material comes from.",
    "warn_why_borrow": "Quotation for the moulding machine and a plan for the cash already in the bank.",
}


def ask_lines(view):
    """Things to ask the owner for: one per raised warning, the missing reason, and unshared groups."""
    lines = []
    for key in WARNING_KEYS:
        item = view["items"][key]
        if item["shown"] and item["data"]["active"]:
            lines.append(ASKS[key])
    reason = view["items"]["owner_reason"]
    if reason["shown"] and reason["data"].strip() == "":
        lines.append("His explanation for lower sales in June and July.")
    not_shared = []
    for group in GROUPS:
        if group not in view["shared"]:
            not_shared.append(group)
    if len(not_shared) > 0:
        lines.append("Share the data not shared yet: " + group_names(not_shared) + ".")
    return lines
