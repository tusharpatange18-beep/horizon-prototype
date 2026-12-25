# assistant.py
# The AI assistant on both screens. Rules (from our project prompt, CLAUDE_CODE_PROMPT.md, and
# the extra rules we set for step 5):
# - Python code calculates every number. The model only (1) picks one function name from a list
#   and (2) writes a few sentences from the figures that function returned. It never does arithmetic.
# - The question buttons never call the model: they show a fixed answer built by code.
# - Code checks every number in the model's answer. If one is not in the figures, or the answer
#   uses digits other than 0-9, we show the fixed answer instead.
# - No key, a failed call or a usage limit: the fixed answer (or, for a typed question, a notice).
# - Lender data comes only from sharing.lender_view(). The owner's typed reason is never sent.

# %% Imports and settings
import os
import re

from dotenv import load_dotenv
from google import genai
from google.genai import errors

import metrics
import sharing
import words

DEFAULT_MODEL = "gemini-3.5-flash-lite"  # used when GEMINI_MODEL is not set in .env
TIMEOUT_MS = 20000  # 20 seconds; the google-genai library counts this timeout in milliseconds
LANGUAGE_FOR_MODEL = {"en": "English", "hi": "Hindi", "mr": "Marathi"}
REASON_NOTE = "(The owner's own statement is shown on screen only. It is never given to the AI.)"
NO_FIGURES = {"rows": []}  # for answers that have no figures, e.g. "cannot be answered"

# A number as written in a text: maybe a minus, digits, maybe commas, maybe a decimal part.
# '(?:...)' groups the decimal part without making re.findall return only that part.
# The minus is part of the number, so '14.03' does not match '-14.03' (a dropped minus is wrong).
NUMBER_PATTERN = r"-?[0-9][0-9,]*(?:\.[0-9]+)?"

# Units the model might use that change what a number means. An answer may use one only if
# the figures use it too (the owner's figures use lakh; the lender's use full rupees).
# Two spellings of crore and thousand in Hindi: with the dot (nukta) as one letter or as two.
UNIT_WORDS = ["crore", "करोड़", "करो\u095c", "करोड", "कोटी", "thousand", "हज़ार", "ह\u095bार", "हजार",
              "lakh", "लाख", "million", "billion"]

# For these questions the model only picks the function; the screen always shows the fixed answer.
# Reason (our rule): loan and repayment answers, and the June-July facts, must be worded by us.
FIXED_ONLY = ["loan", "debt", "sales_drop"]

# %% The functions the model may pick from, with the description the model reads

OWNER_TOOLS = {
    "who_owes": "who owes the business money, and which customer to call first",
    "loan": "whether the owner can afford the new machine loan, and what the monthly payment does to cash",
    "sales_drop": "sales in June and July compared with the other months",
    "what_to_share": "what the lender sees with the owner's share switches now, and which warnings",
    "bank": "money in the bank now, and the lowest bank balance in the year",
}
LENDER_TOOLS = {
    "revenue": "sales month by month for 12 months: is revenue stable",
    "debt": "existing loan, the new EMI, and repayment capacity (DSCR)",
    "top3": "dependence on the top 3 customers, and whether they pay late",
    "unpaid": "money customers owe, bills unpaid for more than 60 days, and who owes the most",
    "ask_owner": "what to ask the owner for before making an offer",
    "bank": "the bank balance at the end, and the lowest balance in the year",
}

# The questions from the challenge brief, as buttons (owner labels are in words.py: ai_q_<name>)
OWNER_BUTTONS = ["who_owes", "loan", "sales_drop", "what_to_share"]
LENDER_BUTTONS = {
    "revenue": "Is revenue stable?",
    "debt": "How much does it already owe, and can it carry ₹45 lakh more?",
    "top3": "How dependent is it on its top 3 customers? Are any of them paying late?",
    "ask_owner": "What should I ask the owner for before I make an offer?",
}

# The lender items each lender function cannot do without (if one is not shared, the answer says
# so). Other items are added only when shared, e.g. the DSCR numbers in "debt".
LENDER_ITEMS = {
    "revenue": ["sales"],
    "debt": ["existing_loan", "new_emi", "loan_request"],
    "top3": ["top3_customers"],
    "unpaid": ["customers_owe", "overdue", "unpaid_by_customer"],
    "ask_owner": [],
    "bank": ["bank", "bank_low"],
}

# Fixed answers for the lender (English). The owner's are in words.py: ai_tpl_<name>.
LENDER_TEMPLATES = {
    "revenue": "Monthly sales averaged {average}. The lowest month was {low_month} at {low}; "
               "the highest was {high_month} at {high}.",
    "debt": "For the new loan of {amount} over {years} years at {rate}% a year, the EMI is {emi}. "
            "The existing term loan has {loan_left} left, with {next_12} due in the next 12 months.",
    "top3": "The top 3 customers make {share} of sales.",
    "unpaid": "Customers owe {total}; {overdue} of it has been unpaid for more than {days} days. "
              "The biggest total is {big_name} ({big_amount}); the most unpaid for more than {days} days "
              "is {old_name} ({old_amount}).",
    "ask_owner": "Ask the owner for these {count} things before making an offer (listed below).",
    "bank": "The bank balance at the end is {bank}. The lowest was {lowest} on {date}.",
}

# Lender wording where the owner's words.py text would be wrong ("your books")
LENDER_TEXT = {
    "ai_cannot": "This cannot be answered from the data shared with you.",
    "ai_figures": "Figures from the shared data (worked out by code)",
    "ai_answer_removed": "The owner changed what is shared, so the last answer was removed. Please ask again.",
}


def text(side, key, language):
    """A screen text for the assistant: the lender's own wording if there is one, else words.py."""
    if side == "lender" and key in LENDER_TEXT:
        return LENDER_TEXT[key]
    return words.say(key, language)


# %% Small helpers


def row(label, value, vouchers):
    """One figure for an answer: what it is, its value as text, and the vouchers behind it."""
    return {"label": label, "value": value, "vouchers": vouchers}


def fill_in(sentence, fill):
    """Put each value into its {name} in the sentence, e.g. {total} -> '₹105.77 lakh'."""
    for name in fill:
        sentence = sentence.replace("{" + name + "}", str(fill[name]))
    return sentence


def answer(answer_text, kind, note, result):
    """What the screen shows. kind: ai, template, offline, none or not_shared."""
    return {"text": answer_text, "kind": kind, "note": note, "rows": result["rows"]}


# %% Owner functions (his own numbers; amounts in lakh, in his language)


def owner_who_owes(numbers, language):
    """Who owes money, and the first three customers on the call list (already in order)."""
    days = metrics.SETTINGS["overdue_days"]
    total = numbers["customers_owe"]
    overdue = numbers["overdue"]
    rows = [row(words.say("owed_label", language), words.lakh(total["value"], language), total["vouchers"]),
            row(words.say("ai_row_overdue", language).replace("{days}", str(days)),
                words.lakh(overdue["value"], language), overdue["vouchers"])]
    for dues in numbers["call_list"][0:3]:  # [0:3] = the first three customers to call
        unpaid_label = dues["customer"] + ": " + words.say("ai_row_unpaid", language)
        old_label = dues["customer"] + ": " + words.say("ai_row_unpaid_old", language).replace("{days}", str(days))
        rows.append(row(unpaid_label, words.lakh(dues["unpaid"]["value"], language), dues["unpaid"]["vouchers"]))
        rows.append(row(old_label, words.lakh(dues["overdue"]["value"], language), dues["overdue"]["vouchers"]))
    first = numbers["call_list"][0]
    fill = {"total": words.lakh(total["value"], language), "first": first["customer"],
            "first_old": words.lakh(first["overdue"]["value"], language), "days": days}
    return {"rows": rows, "fill": fill, "missing": []}


def owner_loan(numbers, language):
    """The loan in our settings (the one he applied for): EMI and the cash left each month."""
    emi = numbers["new_emi"]
    cash_in = numbers["monthly_cash"]
    old_loan = numbers["old_loan_monthly"]
    below = numbers["days_below_zero"]
    left = metrics.cash_left_each_month(cash_in["value"], old_loan["value"], emi)  # code does the sum
    amount = words.lakh(metrics.SETTINGS["new_loan_amount"], language)
    years = metrics.SETTINGS["new_loan_months"] // 12  # 60 months // 12 = 5 years (whole years)
    rate = metrics.SETTINGS["new_loan_rate"]
    rows = [row(words.say("ai_row_loan_asked", language), amount, []),
            row(words.say("loan_years", language), str(years), []),
            row(words.say("loan_rate", language).replace("{rate}", str(rate)), str(rate) + "%", []),
            row(words.say("emi_label", language), words.lakh(emi, language), []),
            row(words.say("cash_in_label", language), words.lakh(cash_in["value"], language), cash_in["vouchers"]),
            row(words.say("old_loan_label", language), words.lakh(old_loan["value"], language), old_loan["vouchers"]),
            row(words.say("left_label", language), words.lakh(left, language), []),
            row(words.say("ai_row_days_below", language), str(below["value"]), below["vouchers"])]
    fill = {"amount": amount, "years": years, "rate": rate, "emi": words.lakh(emi, language),
            "left": words.lakh(left, language), "days": below["value"]}
    return {"rows": rows, "fill": fill, "missing": []}


def owner_sales_drop(numbers, language):
    """June and July against the other months. Facts only: the reason is his to give."""
    facts = numbers["sales_drop"]
    labels = ["ai_row_june", "ai_row_july", "ai_row_other_avg", "ai_row_august"]  # word keys
    parts = ["june", "july", "other_months_average", "august"]  # the matching parts of facts
    rows = []
    for position in range(len(labels)):  # position 0, 1, 2, 3: the same place in both lists
        part = facts[parts[position]]
        rows.append(row(words.say(labels[position], language), words.lakh(part["value"], language), part["vouchers"]))
    rows.append(row(words.say("ai_row_june_bills", language), str(facts["june_bills"]), []))
    rows.append(row(words.say("ai_row_july_bills", language), str(facts["july_bills"]), []))
    fill = {"june": words.lakh(facts["june"]["value"], language), "july": words.lakh(facts["july"]["value"], language),
            "average": words.lakh(facts["other_months_average"]["value"], language)}
    return {"rows": rows, "fill": fill, "missing": []}


def owner_bank(numbers, language):
    """Money in the bank now, and the lowest balance in the year."""
    bank = numbers["bank"]
    lowest = numbers["bank_low"]["lowest"]
    below = numbers["bank_low"]["below_zero"]
    date = words.date_text(lowest["date"], language)
    rows = [row(words.say("bank_label", language), words.lakh(bank["value"], language), bank["vouchers"]),
            row(words.say("ai_row_lowest", language).replace("{date}", date),
                words.lakh(lowest["value"], language), lowest["vouchers"]),
            row(words.say("ai_row_days_below", language), str(below["value"]), below["vouchers"])]
    fill = {"bank": words.lakh(bank["value"], language), "lowest": words.lakh(lowest["value"], language),
            "date": date}
    return {"rows": rows, "fill": fill, "missing": []}


def owner_what_to_share(view, language):
    """What the lender sees with his switches now, and which warnings (from the same view)."""
    seen = 0
    warnings_seen = []
    for key in sharing.NEEDS:
        if sharing.item_is_sent(view, key):
            seen = seen + 1
    for key in sharing.WARNING_KEYS:
        if view["items"][key]["shown"] and view["items"][key]["data"]["active"]:
            warnings_seen.append(row(words.say("ai_row_warning_seen", language),
                                     words.say("item_" + key, language), []))
    rows = [row(words.say("ai_row_items_seen", language), str(seen), []),
            row(words.say("ai_row_items_total", language), str(len(sharing.NEEDS)), []),
            row(words.say("ai_row_warnings_seen", language), str(len(warnings_seen)), [])]
    fill = {"shown": seen, "total": len(sharing.NEEDS), "warnings": len(warnings_seen),
            "needs": lender_needs(view, language)}
    return {"rows": rows + warnings_seen, "fill": fill, "missing": []}


def lender_needs(view, language):
    """The groups the lender still needs to judge the loan (names are optional), in his language."""
    names = []
    for group in sharing.GROUPS:
        if group != "customer_names" and group not in view["shared"]:
            names.append(words.say("group_" + group, language))
    if len(names) == 0:
        return words.say("ai_needs_nothing", language)
    return ", ".join(names)


def strengths_and_worries(numbers, language):
    """What his own books say: strengths and worries, every figure calculated by code."""
    days = metrics.SETTINGS["overdue_days"]
    dscr = numbers["dscr"]
    cash_dscr = numbers["cash_dscr"]
    bank = numbers["bank"]
    overdue = numbers["overdue"]
    below = numbers["days_below_zero"]
    top3 = numbers["top3_customers"]["share"]
    rows = [row(words.say("ai_row_dscr", language), str(dscr["value"]), dscr["vouchers"]),
            row(words.say("ai_row_cash_dscr", language), str(cash_dscr["value"]), cash_dscr["vouchers"]),
            row(words.say("bank_label", language), words.lakh(bank["value"], language), bank["vouchers"]),
            row(words.say("ai_row_overdue", language).replace("{days}", str(days)),
                words.lakh(overdue["value"], language), overdue["vouchers"]),
            row(words.say("ai_row_days_below", language), str(below["value"]), below["vouchers"]),
            row(words.say("ai_row_top3", language), str(top3["value"]) + "%", top3["vouchers"])]
    fill = {"dscr": dscr["value"], "cash_dscr": cash_dscr["value"], "bank": words.lakh(bank["value"], language),
            "overdue": words.lakh(overdue["value"], language), "days": days, "below": below["value"],
            "top3": str(top3["value"]) + "%"}
    return rows, fill


def owner_share_advice(numbers, view, language):
    """'What should I share, and what does it say about me?': what the lender sees and needs,
    then the strengths and worries in his books."""
    result = owner_what_to_share(view, language)
    rows, fill = strengths_and_worries(numbers, language)
    for name in fill:
        result["fill"][name] = fill[name]
    result["rows"] = result["rows"] + rows
    return result


def run_owner_tool(name, numbers, language, view):
    """Run one owner function by its name (the name was checked against OWNER_TOOLS first)."""
    if name == "who_owes":
        return owner_who_owes(numbers, language)
    if name == "loan":
        return owner_loan(numbers, language)
    if name == "sales_drop":
        return owner_sales_drop(numbers, language)
    if name == "what_to_share":
        return owner_share_advice(numbers, view, language)
    return owner_bank(numbers, language)  # the only name left on the list is "bank"


# %% Lender functions (ONLY the lender's view from sharing.py; English, full rupees)


def missing_for(view, keys):
    """The groups the owner has not shared that these items need (empty = all are shown)."""
    missing = []
    for key in keys:
        item = view["items"][key]
        if not item["shown"]:
            for group in item["missing"]:
                if group not in missing:
                    missing.append(group)
    return missing


def shown_data(view, key):
    """The data of one item (only called after missing_for() found nothing missing)."""
    return view["items"][key]["data"]


def lender_revenue(view):
    """Sales of each month, the average, and the lowest and highest month (found by code)."""
    sales = shown_data(view, "sales")
    rows = [row("Sales, 12 months, without GST", words.rupees(sales["total"]["value"]), sales["total"]["vouchers"]),
            row("Monthly average", words.rupees(sales["average"]["value"]), sales["average"]["vouchers"])]
    lowest = sales["months"][0]
    highest = sales["months"][0]
    for month in sales["months"]:
        rows.append(row("Sales in " + words.month_text(month["month"], "en"), words.rupees(month["value"]),
                        month["vouchers"]))
        if month["value"] < lowest["value"]:
            lowest = month
        if month["value"] > highest["value"]:
            highest = month
    fill = {"average": words.rupees(sales["average"]["value"]),
            "low_month": words.month_text(lowest["month"], "en"), "low": words.rupees(lowest["value"]),
            "high_month": words.month_text(highest["month"], "en"), "high": words.rupees(highest["value"])}
    return {"rows": rows, "fill": fill, "missing": []}


def not_shared_sentence(view, key, what):
    """'DSCR from profit is not shared (needs: Costs and profit).' for an item that is hidden."""
    return what + " is not shared (needs: " + sharing.group_names(view["items"][key]["missing"]) + ")."


DSCR_NAMES = {"dscr": "DSCR from profit", "cash_dscr": "DSCR from cash"}


def debt_extras(view):
    """The parts of the debt answer that are added only when shared: DSCR numbers, supplier bills."""
    rows = []
    more = []
    for key in DSCR_NAMES:
        what = DSCR_NAMES[key]  # e.g. "DSCR from profit"
        if view["items"][key]["shown"]:
            value = str(shown_data(view, key)["value"]) + " times"
            rows.append(row(what, value, shown_data(view, key)["vouchers"]))
            more.append(what + " is " + value + ".")
        else:
            more.append(not_shared_sentence(view, key, what))
    if view["items"]["suppliers_owed"]["shown"]:
        owed = shown_data(view, "suppliers_owed")
        rows.append(row("Unpaid supplier bills", words.rupees(owed["value"]), owed["vouchers"]))
    return rows, more


def lender_debt(view):
    """Existing loan and the new loan with its EMI; DSCR and supplier bills when shared."""
    loan = shown_data(view, "existing_loan")
    request = shown_data(view, "loan_request")
    emi = shown_data(view, "new_emi")
    years = request["months"] // 12  # 60 months // 12 = 5 years (whole years)
    rows = [row("New loan asked for", words.rupees(request["amount"]), []),
            row("Years", str(years), []),
            row("Interest rate", str(request["rate"]) + "% a year", []),
            row("New EMI", words.rupees(emi), []),
            row("Existing term loan left", words.rupees(loan["left"]["value"]), loan["left"]["vouchers"]),
            row("Existing loan payments, next 12 months", words.rupees(loan["next_12"]["value"]),
                loan["next_12"]["vouchers"])]
    extra_rows, more = debt_extras(view)
    fill = {"amount": words.rupees(request["amount"]), "years": years, "rate": request["rate"],
            "emi": words.rupees(emi), "loan_left": words.rupees(loan["left"]["value"]),
            "next_12": words.rupees(loan["next_12"]["value"])}
    return {"rows": rows + extra_rows, "fill": fill, "missing": [], "more": more}


def top3_payment_rows(payments, days):
    """For each top-3 customer: days to pay and the amount unpaid for too long; also who is late."""
    rows = []
    late = []
    for payment in payments:
        rows.append(row(payment["customer"] + ": average days to pay", str(payment["days_to_pay"]["value"]),
                        payment["days_to_pay"]["vouchers"]))
        rows.append(row(payment["customer"] + ": unpaid for more than " + str(days) + " days",
                        words.rupees(payment["overdue"]["value"]), payment["overdue"]["vouchers"]))
        if payment["overdue"]["value"] > 0:
            late.append(payment["customer"])
    return rows, late


def lender_top3(view):
    """Top 3 share of sales, each customer's share, and how they pay."""
    days = metrics.SETTINGS["overdue_days"]
    top = shown_data(view, "top3_customers")
    rows = [row("Top 3 customers, share of sales", str(top["share"]["value"]) + "%", top["share"]["vouchers"])]
    for customer in top["customers"]:
        rows.append(row(customer["customer"] + ": share of sales", str(customer["share"]) + "%", customer["vouchers"]))
    fill = {"share": str(top["share"]["value"]) + "%"}
    if not view["items"]["top3_payment"]["shown"]:  # how they pay needs unpaid bills too
        more = [not_shared_sentence(view, "top3_payment", "How they pay")]
        return {"rows": rows, "fill": fill, "missing": [], "more": more}
    payment_rows, late = top3_payment_rows(shown_data(view, "top3_payment"), days)
    late_text = "none"
    if len(late) > 0:
        late_text = ", ".join(late)
    more = ["Among them, with bills unpaid for more than " + str(days) + " days: " + late_text + "."]
    return {"rows": rows + payment_rows, "fill": fill, "missing": [], "more": more}


def biggest(customers, part):
    """The customer with the largest amount in one part of the row ('unpaid' or 'overdue')."""
    found = customers[0]
    for dues in customers:
        if dues[part]["value"] > found[part]["value"]:
            found = dues
    return found


def lender_unpaid(view):
    """Money customers owe, the part unpaid for too long, and every customer's amounts."""
    days = metrics.SETTINGS["overdue_days"]
    total = shown_data(view, "customers_owe")
    overdue = shown_data(view, "overdue")
    customers = shown_data(view, "unpaid_by_customer")
    rows = [row("Customers owe", words.rupees(total["value"]), total["vouchers"]),
            row("Unpaid for more than " + str(days) + " days", words.rupees(overdue["value"]), overdue["vouchers"])]
    for dues in customers:
        rows.append(row(dues["customer"] + ": unpaid", words.rupees(dues["unpaid"]["value"]), dues["unpaid"]["vouchers"]))
        rows.append(row(dues["customer"] + ": unpaid for more than " + str(days) + " days",
                        words.rupees(dues["overdue"]["value"]), dues["overdue"]["vouchers"]))
    big = biggest(customers, "unpaid")  # found by code, not by the model
    old = biggest(customers, "overdue")
    fill = {"total": words.rupees(total["value"]), "overdue": words.rupees(overdue["value"]), "days": days,
            "big_name": big["customer"], "big_amount": words.rupees(big["unpaid"]["value"]),
            "old_name": old["customer"], "old_amount": words.rupees(old["overdue"]["value"])}
    return {"rows": rows, "fill": fill, "missing": []}


def lender_ask_owner(view):
    """The same list as the lender screen's 'Ask the owner for' box."""
    rows = []
    number = 1
    for line in sharing.ask_lines(view):
        rows.append(row("Ask " + str(number), line, []))
        number = number + 1
    return {"rows": rows, "fill": {"count": len(rows)}, "missing": []}


def lender_bank(view):
    """Bank balance at the end and the lowest balance."""
    bank = shown_data(view, "bank")
    lowest = shown_data(view, "bank_low")["lowest"]
    below = shown_data(view, "bank_low")["below_zero"]
    date = words.date_text(lowest["date"], "en")
    rows = [row("Bank balance at the end", words.rupees(bank["value"]), bank["vouchers"]),
            row("Lowest bank balance (on " + date + ")", words.rupees(lowest["value"]), lowest["vouchers"]),
            row("Calendar days below zero", str(below["value"]), below["vouchers"])]
    fill = {"bank": words.rupees(bank["value"]), "lowest": words.rupees(lowest["value"]), "date": date}
    return {"rows": rows, "fill": fill, "missing": []}


def run_lender_tool(name, view):
    """Run one lender function by name, or say which groups are missing if not everything is shared."""
    missing = missing_for(view, LENDER_ITEMS[name])
    if len(missing) > 0:
        return {"rows": [], "fill": {}, "missing": missing}
    if name == "revenue":
        return lender_revenue(view)
    if name == "debt":
        return lender_debt(view)
    if name == "top3":
        return lender_top3(view)
    if name == "unpaid":
        return lender_unpaid(view)
    if name == "ask_owner":
        return lender_ask_owner(view)
    return lender_bank(view)  # the only name left on the list is "bank"


def run_tool(side, name, numbers, language, view):
    """Owner functions may use his own numbers; lender functions get only the view."""
    if side == "owner":
        return run_owner_tool(name, numbers, language, view)
    return run_lender_tool(name, view)


def tools_for(side):
    """The function list for one side."""
    if side == "owner":
        return OWNER_TOOLS
    return LENDER_TOOLS


# %% Fixed answers (no model)


def template_text(side, name, result, language):
    """The fixed sentence for one function, filled with figures from code."""
    if side == "owner":
        return fill_in(words.say("ai_tpl_" + name, language), result["fill"])
    sentence = fill_in(LENDER_TEMPLATES[name], result["fill"])
    for extra in result.get("more", []):  # extra sentences built by code, e.g. for DSCR
        sentence = sentence + " " + extra
    return sentence


def not_shared_answer(result):
    """For the lender, when a function needs data the owner has not shared."""
    message = ("Not shared by the owner: " + sharing.group_names(result["missing"])
               + ". You can ask for it with the Request buttons on this screen.")
    return answer(message, "not_shared", "", NO_FIGURES)


def safe_view(view):
    """A copy of the lender's view for the assistant with the owner's typed reason taken out.
    Only whether he sent one is kept, so the 'ask for his reason' line still works."""
    items = dict(view["items"])  # a new dictionary, so the screen's own view is not changed
    reason = items["owner_reason"]
    if reason["shown"] and reason["data"].strip() != "":
        items["owner_reason"] = {"shown": True, "data": REASON_NOTE}  # a fixed note, not his words
    return {"shared": view["shared"], "names_hidden": view["names_hidden"], "items": items}


def button_answer(side, name, numbers, language, view):
    """A question button: always the fixed answer, so it works with no key and no model."""
    result = run_tool(side, name, numbers, language, safe_view(view))
    if len(result["missing"]) > 0:
        return not_shared_answer(result)
    return answer(template_text(side, name, result, language), "template", "", result)


# %% Talking to Gemini (the only place that does)


def make_model():
    """The Gemini client and model name, or None when there is no API key."""
    load_dotenv()  # reads .env into the environment (does nothing if there is no .env file)
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key == "":
        return None
    name = os.environ.get("GEMINI_MODEL", "").strip()
    if name == "":
        name = DEFAULT_MODEL
    client = genai.Client(api_key=key, http_options={"timeout": TIMEOUT_MS})
    return {"client": client, "name": name}


def call_model(model, prompt, choices):
    """Send one prompt and return the reply text. With choices, Gemini must reply with exactly
    one of them ('text/x.enum'). Raises an error if the call fails; the callers catch it."""
    config = {}
    if choices is not None:
        config = {"response_mime_type": "text/x.enum",
                  "response_schema": {"type": "STRING", "enum": choices}}
    response = model["client"].models.generate_content(model=model["name"], contents=prompt, config=config)
    if response.text is None:  # e.g. the reply was blocked
        return ""
    return response.text.strip()


def offline_text(error, side, language):
    """What to say when the model failed before picking a function: limit (429) or not available."""
    if isinstance(error, errors.APIError) and error.code == 429:
        return text(side, "ai_offline_limit", language)
    return text(side, "ai_offline", language)


def failure_note(error, side, language):
    """Why the model could not answer: the usage limit (code 429) or any other failure."""
    if isinstance(error, errors.APIError) and error.code == 429:
        return text(side, "ai_note_limit", language)
    return text(side, "ai_note_failed", language)


# %% Prompts


def pick_prompt(question, tools):
    """Ask the model to pick one function name. It sees names and descriptions, no data."""
    lines = ["Choose the one function that answers the question below.",
             "Reply with only the function name, or none if no function fits.", "", "Functions:"]
    for name in tools:
        lines.append("- " + name + ": " + tools[name])
    lines.append("")
    lines.append("Question: " + question)
    return "\n".join(lines)


def write_prompt(question, side, language, rows):
    """Ask the model to answer from the figures only. The figures were calculated by code."""
    reader = "a credit officer at a lender"
    if side == "owner":
        reader = "the business owner, who is not an accountant"
    lines = ["You answer a question from " + reader + " about a small factory's accounts.", "Rules:",
             "- Use only the figures listed below. Copy each figure exactly as it is written.",
             "- Write numbers only with the digits 0-9. Never use Devanagari or any other digits.",
             "- Do not calculate, round or convert, and add no number, date or count that is not in the figures.",
             "- Do not write voucher numbers. Do not use crore, thousand or any unit not in the figures.",
             "- Do not recommend approving or declining a loan.",
             "- Write 2 to 4 short sentences in " + LANGUAGE_FOR_MODEL[language] + ", plain text, no Markdown.",
             "- If the figures do not answer the question, say so.", "", "Figures:"]
    for item in rows:
        lines.append("- " + item["label"] + ": " + item["value"])
    lines.append("")
    lines.append("Question: " + question)
    return "\n".join(lines)


# %% Checking the model's answer


def other_digits(answer_text):
    """True if the text has digits other than 0-9, e.g. Devanagari '२१'."""
    for character in answer_text:
        if character.isdigit() and character not in "0123456789":
            return True
    return False


def plain_numbers_text(text_value):
    """Prepare a text for number reading: drop '₹' so '-₹14.03' reads as -14.03, and turn the
    typographic minus '−' into the plain '-'."""
    return text_value.replace("₹", "").replace("\u2212", "-")


def figures_text(rows):
    """All labels and values of the figures as one text."""
    parts = []
    for item in rows:
        parts.append(item["label"] + " " + item["value"])
    return "\n".join(parts)


def allowed_numbers(rows):
    """Every number written in the figures (labels and values), with its sign."""
    allowed = []
    for piece in re.findall(NUMBER_PATTERN, plain_numbers_text(figures_text(rows))):
        allowed.append(float(piece.replace(",", "")))  # '-14,03,433.16' -> -1403433.16
    return allowed


def wrong_numbers(answer_text, rows):
    """The numbers in the answer that are not in the figures (a dropped or added minus counts)."""
    allowed = allowed_numbers(rows)
    wrong = []
    for piece in re.findall(NUMBER_PATTERN, plain_numbers_text(answer_text)):
        if float(piece.replace(",", "")) not in allowed and piece not in wrong:
            wrong.append(piece)
    return wrong


def wrong_unit(answer_text, rows):
    """The first unit word in the answer that the figures never use, or '' if there is none."""
    answer_lower = answer_text.lower()  # lower() so 'Crore' and 'crore' are the same
    figures_lower = figures_text(rows).lower()
    for unit in UNIT_WORDS:
        if unit in answer_lower and unit not in figures_lower:
            return unit
    return ""


def check_answer(answer_text, rows, side, language):
    """'' if the answer may be shown; otherwise the note that says why the fixed answer is shown."""
    if answer_text.strip() == "":
        return text(side, "ai_note_empty", language)
    if other_digits(answer_text):
        return text(side, "ai_note_digits", language)
    wrong = wrong_numbers(answer_text, rows)
    if len(wrong) > 0:
        return text(side, "ai_note_numbers", language).replace("{numbers}", ", ".join(wrong))
    unit = wrong_unit(answer_text, rows)
    if unit != "":
        return text(side, "ai_note_units", language).replace("{unit}", unit)
    return ""


# %% A typed question: the model picks, code runs and checks


def written_answer(model, question, side, name, language, result):
    """The model writes the answer from the figures; code checks it or falls back to the fixed one."""
    fixed = template_text(side, name, result, language)
    try:
        written = call_model(model, write_prompt(question, side, language, result["rows"]), None)
    except Exception as error:  # any failure (network, time-out, key, limit): show the fixed answer
        return answer(fixed, "template", failure_note(error, side, language), result)
    problem = check_answer(written, result["rows"], side, language)
    if problem != "":
        return answer(fixed, "template", problem, result)
    return answer(written, "ai", "", result)


def typed_answer(question, side, numbers, language, view):
    """Answer a question the person typed. The model only picks a name from our list."""
    model = make_model()
    if model is None:  # no API key: say so; the buttons still work
        return answer(text(side, "ai_offline", language), "offline", "", NO_FIGURES)
    tools = tools_for(side)
    choices = list(tools.keys())
    choices.append("none")
    try:
        name = call_model(model, pick_prompt(question, tools), choices)
    except Exception as error:  # any failure: say the AI is not available (no function picked yet)
        return answer(offline_text(error, side, language), "offline", "", NO_FIGURES)
    if name not in tools:  # "none", or anything that is not on our list
        return answer(text(side, "ai_cannot", language), "none", "", NO_FIGURES)
    result = run_tool(side, name, numbers, language, safe_view(view))
    if len(result["missing"]) > 0:
        return not_shared_answer(result)
    if name in FIXED_ONLY:  # the model only picked; these answers are always our fixed words
        return answer(template_text(side, name, result, language), "template", "", result)
    return written_answer(model, question, side, name, language, result)
