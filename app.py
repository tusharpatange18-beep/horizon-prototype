# app.py
# The Horizon prototype. Run with:  streamlit run app.py
# A switch at the top picks the owner screen (phone first) or the lender screen (built in step 4).
# This file only shows numbers. Every number is calculated in metrics.py; words come from words.py.

# %% Imports
import streamlit as st

import load_data
import metrics
import sharing
import assistant
import words

st.set_page_config(page_title="Horizon: loan for Shree Ganesh Polymers")

# %% Load every number once


@st.cache_data
def load_numbers():
    """Build the database in memory from the XML and calculate every number.
    st.cache_data runs this once and reuses the result on every rerun and for every visitor."""
    conn = load_data.build_database(load_data.XML_PATH, ":memory:")  # in memory: no file to clash over
    numbers = metrics.all_numbers(conn)
    conn.close()
    return numbers


def screen_name(code):
    """Label for the screen switch."""
    if code == "owner":
        return "Owner (Mr. Kulkarni)"
    return "Lender (Ms. Iyer)"


# %% Owner screen, section 1: money in the bank and money customers owe


def show_money(numbers, language):
    with st.container(border=True):
        st.subheader(words.say("money_heading", language))
        bank_column, owed_column = st.columns(2)  # side by side; stacks on a phone
        bank_column.metric(words.say("bank_label", language), words.lakh(numbers["bank"]["value"], language))
        owed_column.metric(words.say("owed_label", language),
                           words.lakh(numbers["customers_owe"]["value"], language))
        line = words.say("overdue_line", language)
        st.caption(line.format(amount=words.lakh(numbers["overdue"]["value"], language),
                               days=metrics.SETTINGS["overdue_days"]))


# %% Owner screen, section 2: who to call first, and why


def old_bill_customer_lines(dues, language):
    """The 'why' lines for a customer with bills unpaid for more than the set days, as sentences."""
    days = metrics.SETTINGS["overdue_days"]
    # Total owed and the old part in one line, so the two numbers are read together
    lines = [words.say("call_owes_old", language).format(
        total=words.lakh(dues["unpaid"]["value"], language),
        amount=words.lakh(dues["overdue"]["value"], language), days=days)]
    lines.append(words.say("call_oldest", language).format(days=dues["oldest_age_days"]))
    if dues["last_receipt_date"] is None:
        lines.append(words.say("call_never_paid", language))
    else:
        lines.append(words.say("call_last_paid", language).format(
            date=words.date_text(dues["last_receipt_date"], language)))
    # Still sending bills to someone who has paid nothing for longer than the set days
    not_paying = dues["days_since_last_receipt"] is None or dues["days_since_last_receipt"] > days
    bill_count = len(dues["bills_since_last_receipt"])
    if not_paying and bill_count > 0:
        lines.append(words.say("call_still_billing", language).format(count=bill_count))
    return lines


def others_table(others, language):
    """Rows for the customers who owe money but have no bill unpaid for more than the set days."""
    rows = []
    for dues in others:
        last_paid = ""
        if dues["last_receipt_date"] is not None:
            last_paid = words.date_text(dues["last_receipt_date"], language)
        rows.append({words.say("col_customer", language): dues["customer"],
                     words.say("col_owes", language): words.lakh(dues["unpaid"]["value"], language),
                     words.say("col_oldest", language): dues["oldest_age_days"],
                     words.say("col_last_paid", language): last_paid})
    return rows


def show_call_list(numbers, language):
    days = metrics.SETTINGS["overdue_days"]
    old_bills = []  # customers with a bill unpaid for more than the set days
    others = []
    for dues in numbers["call_list"]:  # already sorted: most old unpaid money first
        if dues["overdue"]["value"] > 0:
            old_bills.append(dues)
        else:
            others.append(dues)
    with st.container(border=True):
        st.subheader(words.say("call_heading", language))
        if len(old_bills) == 0:
            st.success(words.say("call_nobody_old", language).format(days=days))
        for dues in old_bills:
            with st.container(border=True):
                st.markdown("**" + dues["customer"] + "**")
                for line in old_bill_customer_lines(dues, language):
                    st.markdown("- " + line)
        if len(others) > 0:
            with st.expander(words.say("call_others", language).format(days=days)):
                st.table(others_table(others, language), hide_index=True,
                         alt="Customers who owe money, none unpaid for more than the set days")


# %% Owner screen, section 3: can I afford the loan?


def show_loan(numbers, language):
    rate = metrics.SETTINGS["new_loan_rate"]
    with st.container(border=True):
        st.subheader(words.say("loan_heading", language))
        amount_in_lakh = st.slider(words.say("loan_amount", language), 5, 100, 45, step=1,
                                   key="loan_lakh", persist_state="session")
        years = st.slider(words.say("loan_years", language), 1, 10, 5, key="loan_years",
                          persist_state="session")
        st.caption(words.say("loan_rate", language).format(rate=rate))
        new_emi = metrics.emi(amount_in_lakh * 100000, rate, years * 12)  # lakh -> rupees, years -> months
        cash_in = numbers["monthly_cash"]["value"]
        old_loan = numbers["old_loan_monthly"]["value"]
        left = metrics.cash_left_each_month(cash_in, old_loan, new_emi)
        st.metric(words.say("emi_label", language), words.lakh(new_emi, language))
        cash_column, old_column = st.columns(2)
        cash_column.metric(words.say("cash_in_label", language), words.lakh(cash_in, language))
        old_column.metric(words.say("old_loan_label", language), words.lakh(old_loan, language))
        st.metric(words.say("left_label", language), words.lakh(left, language))
        below = numbers["days_below_zero"]
        st.caption(words.say("left_average_note", language).format(
            days=below["value"], first=words.date_text(below["first_date"], language),
            last=words.date_text(below["last_date"], language)))
        if left < 0:
            st.error(words.say("left_short", language).format(amount=words.lakh(-left, language)))
        st.caption(words.say("cash_note", language))


# %% Owner screen, section 4: why did sales drop in June and July? (facts only)


def sales_chart_data(numbers, language):
    """Two columns for the bar chart: month name and sales in lakh, in date order."""
    month_column = words.say("drop_chart_month", language)
    sales_column = words.say("drop_chart_sales", language)
    data = {month_column: [], sales_column: []}
    for month in numbers["monthly_sales"]:
        data[month_column].append(words.month_text(month["month"], language))
        data[sales_column].append(words.in_lakh(month["value"]))
    return data, month_column, sales_column


def bills_sentence(facts, language):
    """Number of bills in June and July compared with other months."""
    june = facts["june_bills"]
    # Same count in June, July, and in the lowest and highest of the other months
    same_everywhere = (june == facts["july_bills"] and june == facts["other_bills_lowest"]
                       and june == facts["other_bills_highest"])
    if same_everywhere:
        return words.say("drop_fact_bills_same", language).format(count=june)
    return words.say("drop_fact_bills", language).format(
        june_bills=june, july_bills=facts["july_bills"],
        low=facts["other_bills_lowest"], high=facts["other_bills_highest"])


def customers_sentence(facts, language):
    """How many customers bought in June and July, and how many bought less."""
    customers = facts["customers"]
    if customers["bought_every_month"] == customers["customers"]:  # every customer bought in both months
        return words.say("drop_fact_customers_all", language).format(
            total=customers["customers"], less=customers["bought_less"])
    return words.say("drop_fact_customers", language).format(
        every=customers["bought_every_month"], total=customers["customers"], less=customers["bought_less"])


def drop_fact_lines(facts, language):
    """The facts about June and July as sentences. No reasons: the owner gives those."""
    lines = [words.say("drop_fact_months", language).format(
        june=words.lakh(facts["june"]["value"], language), july=words.lakh(facts["july"]["value"], language),
        usual=words.lakh(facts["other_months_average"]["value"], language))]
    lines.append(bills_sentence(facts, language))
    lines.append(customers_sentence(facts, language))
    if len(facts["price_changes"]) == 0:
        lines.append(words.say("drop_fact_prices_same", language))
    else:
        lines.append(words.say("drop_fact_prices_changed", language).format(items=", ".join(facts["price_changes"])))
    lines.append(words.say("drop_fact_august", language).format(
        august=words.lakh(facts["august"]["value"], language)))
    return lines


def show_sales_drop(numbers, language):
    with st.container(border=True):
        st.subheader(words.say("drop_heading", language))
        data, month_column, sales_column = sales_chart_data(numbers, language)
        st.bar_chart(data, x=month_column, y=sales_column, sort=False, height=220,
                     alt=words.say("drop_chart_alt", language))
        st.markdown(words.say("drop_facts_intro", language))
        for line in drop_fact_lines(numbers["sales_drop"], language):
            st.markdown("- " + line)
        # The owner's own reason. persist_state keeps it when someone switches to the lender screen.
        st.text_area(words.say("drop_reason_label", language), key="owner_reason",
                     placeholder=words.say("drop_reason_placeholder", language), persist_state="session")
        show_reason_sending(numbers, language)


OWNER_STATEMENT_TITLE = "Owner's statement (his own words, not checked against the books)"


def show_statement(reason):
    """The owner's reason in a box as plain text: no Markdown or HTML, and long lines wrap on a phone.
    Used on both screens, so the owner sees exactly what the lender sees."""
    with st.container(border=True):
        st.markdown("**" + OWNER_STATEMENT_TITLE + "**")  # our fixed title; his words are below
        st.text(reason, wrap=True, width="stretch")


def show_reason_sending(numbers, language):
    """The tick that sends his reason, the exact text the lender will get, and the name check."""
    st.toggle(words.say("send_reason", language), key="send_reason", persist_state="session")  # starts off
    if st.session_state.get("send_reason", False) is not True:
        st.caption(words.say("send_reason_off", language))
        return  # not ticked: nothing is sent
    st.caption(words.say("send_reason_check", language))  # nicknames and Hindi/Marathi spellings slip past
    reason = st.session_state.get("owner_reason", "")
    # The same sharing function as the lender screen, so this shows exactly what the lender gets
    view = sharing.lender_view(numbers, sharing.shared_from_switches(st.session_state),
                               sharing.reason_for_lender(st.session_state))
    found = []
    if view["names_hidden"]:
        found = sharing.names_in_reason(reason, numbers["customer_names"])
    if len(found) > 0:
        st.error(words.say("send_reason_blocked", language).format(names=", ".join(found)))
    elif not view["items"]["owner_reason"]["shown"]:
        st.warning(words.say("send_reason_needs_sales", language))
    elif reason.strip() == "":
        st.caption(words.say("send_reason_empty", language))
    else:
        st.markdown("**" + words.say("send_reason_exact", language) + "**")
        show_statement(view["items"]["owner_reason"]["data"])  # exactly as the lender sees it


# %% Requests from the lender (stored for this session; see DECISIONS.md)


def request_groups(groups):
    """Lender clicked Request: mark each missing group as waiting for the owner."""
    for group in groups:
        st.session_state["requests"][group] = "waiting"


def grant_request(group):
    """Owner clicked 'Share it': turn the switch on. Runs before the switches are drawn."""
    st.session_state["share_" + group] = True
    st.session_state["requests"][group] = "shared"


def decline_request(group):
    """Owner clicked 'Not now'."""
    st.session_state["requests"][group] = "declined"


def waiting_requests():
    """Groups the lender asked for that the owner has not answered or shared yet."""
    waiting = []
    for group in sharing.GROUPS:
        asked = st.session_state["requests"].get(group) == "waiting"
        if asked and not st.session_state.get("share_" + group, False):
            waiting.append(group)
    return waiting


# %% Owner screen, section 5: what to share, with the lender's requests and a preview


def show_requests(language):
    for group in waiting_requests():
        with st.container(border=True):
            st.markdown(words.say("request_line", language).format(group=words.say("group_" + group, language)))
            with st.container(horizontal=True):
                st.button(words.say("request_share", language), key="grant_" + group, type="primary",
                          on_click=grant_request, args=(group,))  # args must be a tuple: (group,) with a comma
                st.button(words.say("request_not_now", language), key="decline_" + group,
                          on_click=decline_request, args=(group,))


def item_label(key, language):
    """The name of one lender item, e.g. 'Money in the bank'."""
    return words.say("item_" + key, language).format(days=metrics.SETTINGS["overdue_days"])


def show_preview(numbers, language):
    """What the lender will see, built by the same sharing function the lender screen uses."""
    view = sharing.lender_view(numbers, sharing.shared_from_switches(st.session_state),
                               sharing.reason_for_lender(st.session_state))
    sees = []
    not_sees = []
    for key in sharing.NEEDS:
        if sharing.item_is_sent(view, key):
            sees.append(item_label(key, language))
        else:
            not_sees.append(item_label(key, language))
    with st.expander(words.say("preview_heading", language), expanded=True):
        st.markdown("**" + words.say("preview_sees", language) + "** " + "; ".join(sees))
        if len(not_sees) > 0:
            st.markdown("**" + words.say("preview_not_sees", language) + "** " + "; ".join(not_sees))
        if view["names_hidden"]:
            st.caption(words.say("preview_names_hidden", language))
        if sharing.item_is_sent(view, "owner_reason"):
            st.caption(words.say("preview_reason_note", language))


def show_sharing(numbers, language):
    with st.container(border=True):
        st.subheader(words.say("share_heading", language))
        show_requests(language)
        st.caption(words.say("share_intro", language))
        for group in sharing.GROUPS:
            # One switch per group, off until the owner turns it on. Key: share_sales, share_bank_balance, ...
            st.toggle(words.say("group_" + group, language), key="share_" + group, persist_state="session")
            st.caption(words.say("group_" + group + "_help", language))
        show_preview(numbers, language)


# %% Assumptions, shown on screen


def show_assumptions(language):
    settings = metrics.SETTINGS  # short name for the settings block
    start = words.date_text(settings["period_start"], language)
    end = words.date_text(settings["period_end"], language)
    lines = [words.say("assume_period", language).format(start=start, end=end),
             words.say("assume_sales", language),
             words.say("assume_overdue", language).format(days=settings["overdue_days"]),
             words.say("assume_new_loan", language).format(amount=words.lakh(settings["new_loan_amount"], language),
                                                          rate=settings["new_loan_rate"], months=settings["new_loan_months"]),
             words.say("assume_old_loan", language).format(
                 principal=words.lakh(settings["old_loan_principal_per_month"], language), rate=settings["old_loan_rate"]),
             words.say("assume_cash", language)]
    with st.expander(words.say("assume_heading", language)):
        for line in lines:
            st.markdown("- " + line)


# %% The owner screen, in the order set in our project prompt


def owner_screen(numbers):
    language = st.segmented_control("Language / भाषा", words.LANGUAGES, default="en", required=True,
                                    format_func=words.language_name, key="language", persist_state="session")
    st.title(words.say("title", language))
    start = words.date_text(metrics.SETTINGS["period_start"], language)
    end = words.date_text(metrics.SETTINGS["period_end"], language)
    st.caption(words.say("period", language).format(start=start, end=end))
    if len(waiting_requests()) > 0:  # the lender asked for something: tell the owner at the top
        st.warning(words.say("request_notice", language))
    show_money(numbers, language)
    show_call_list(numbers, language)
    show_loan(numbers, language)
    show_sales_drop(numbers, language)
    show_sharing(numbers, language)
    show_owner_assistant(numbers, language)
    show_assumptions(language)


# %% Lender screen: helpers
# The lender screen gets ONLY the view from sharing.lender_view(). It never reads the full numbers.
# It is in English (the credit officer's language) and uses full rupees, e.g. ₹6,55,78,062.50.


def request_status(groups):
    """What happened to earlier requests for these groups, as a short sentence (or '')."""
    notes = []
    for group in groups:
        status = st.session_state["requests"].get(group)
        if status == "waiting":
            notes.append(words.say("group_" + group, "en") + ": requested, waiting for the owner")
        elif status == "declined":
            notes.append(words.say("group_" + group, "en") + ": owner said not now")
    return "; ".join(notes)


def available(view, key, place):
    """True if the lender may see this item. If not, show 'Not shared' and a Request button.
    place makes the button key unique when the same item appears twice on the screen."""
    item = view["items"][key]
    if item["shown"]:
        return True
    st.markdown("**Not shared.** Needs: " + sharing.group_names(item["missing"]))
    status = request_status(item["missing"])
    if status != "":
        st.caption(status)
    st.button("Request", key="request_" + place + "_" + key, icon=":material/send:",
              on_click=request_groups, args=(item["missing"],))
    return False


def data(view, key):
    """The shared data of one item (only call after available() returned True)."""
    return view["items"][key]["data"]


def show_vouchers(result, label="Source vouchers"):
    """A fold-out list of the voucher numbers behind one number, and its note.
    label is the fold-out's title; the count of vouchers is added after it."""
    with st.expander(label + " (" + str(len(result["vouchers"])) + ")"):
        if result.get("note", "") != "":
            st.caption(result["note"])
        st.caption(", ".join(result["vouchers"]))


def show_customer_vouchers(rows, field, what):
    """One fold-out per customer, e.g. the unpaid bills behind each customer's amount.
    field is the part of the row that holds the vouchers; None means the row holds them itself."""
    for row in rows:
        source = row  # the row itself has a "vouchers" list
        if field is not None:
            source = row[field]  # the vouchers sit inside one part of the row, e.g. row["unpaid"]
        show_vouchers(source, row["customer"] + ": " + what)


def lakh(amount):
    """Short form for the summary cards, e.g. '₹66.91 lakh'."""
    return words.lakh(amount, "en")


# %% Lender screen: summary first


def summary_repayment(view):
    with st.container(border=True, height="stretch"):
        st.markdown("**Repayment capacity (DSCR)**")
        if available(view, "dscr", "summary"):
            st.metric("From profit", str(data(view, "dscr")["value"]) + " times")
            st.caption("Operating profit, before tax, drawings and depreciation, ÷ yearly loan payments")
        if available(view, "cash_dscr", "summary"):
            st.metric("From cash", str(data(view, "cash_dscr")["value"]) + " times")
            st.caption("Bank change + loan payments, before tax and drawings, ÷ yearly loan payments")


def summary_sales(view):
    with st.container(border=True, height="stretch"):
        st.markdown("**Monthly sales**")
        if available(view, "sales", "summary"):
            sales = data(view, "sales")
            st.metric("Average per month", lakh(sales["average"]["value"]))
            st.caption("12 months total " + lakh(sales["total"]["value"]) + ", without GST")


def summary_debt(view):
    with st.container(border=True, height="stretch"):
        st.markdown("**Existing debt**")
        if available(view, "existing_loan", "summary"):
            st.metric("Term loan left", lakh(data(view, "existing_loan")["left"]["value"]))
        if available(view, "suppliers_owed", "summary"):
            st.caption("Owed to suppliers: " + lakh(data(view, "suppliers_owed")["value"]))


def summary_top3(view):
    with st.container(border=True, height="stretch"):
        st.markdown("**Top 3 customers**")
        if available(view, "top3_customers", "summary"):
            top3 = data(view, "top3_customers")
            st.metric("Share of sales", str(top3["share"]["value"]) + "%")
            names = []
            for row in top3["customers"]:
                names.append(row["customer"])
            st.caption(", ".join(names))


def summary_unpaid(view):
    days = metrics.SETTINGS["overdue_days"]
    with st.container(border=True, height="stretch"):
        st.markdown("**Customer bills unpaid for more than " + str(days) + " days**")
        if available(view, "overdue", "summary"):
            st.metric("Unpaid > " + str(days) + " days", lakh(data(view, "overdue")["value"]))
        if available(view, "customers_owe", "summary"):
            st.caption("Out of " + lakh(data(view, "customers_owe")["value"]) + " customers owe in total")




def summary_warnings(view):
    raised = 0
    not_available = 0
    for key in sharing.WARNING_KEYS:
        item = view["items"][key]
        if not item["shown"]:
            not_available = not_available + 1
        elif item["data"]["active"]:
            raised = raised + 1
    with st.container(border=True, height="stretch"):
        st.markdown("**Warnings**")
        checks_run = len(sharing.WARNING_KEYS) - not_available
        st.metric("Warnings raised", str(raised) + " in " + str(checks_run) + " checks run")
        if not_available > 0:
            st.caption(str(not_available) + " checks need data the owner has not shared (see Warnings below)")


def raised_warning_names(view):
    """The headings of the warnings that are shared and raised, e.g. 'Bank balance below zero'."""
    names = []
    for key in sharing.WARNING_KEYS:
        item = view["items"][key]
        if item["shown"] and item["data"]["active"]:
            heading = item_label(key, "en").replace("Check: ", "")
            names.append(heading[0].upper() + heading[1:])  # first letter as a capital
    return names


def show_lender_summary(view):
    st.subheader("Summary")
    raised = raised_warning_names(view)
    if len(raised) > 0:  # the raised warnings first, so they are seen in the first minute
        st.warning("Warnings raised: " + "; ".join(raised) + ". Details under Warnings below.")
    first_row = st.columns(3)
    with first_row[0]:
        summary_repayment(view)
    with first_row[1]:
        summary_sales(view)
    with first_row[2]:
        summary_debt(view)
    second_row = st.columns(3)
    with second_row[0]:
        summary_top3(view)
    with second_row[1]:
        summary_unpaid(view)
    with second_row[2]:
        summary_warnings(view)


# %% Lender screen: details behind each number


def show_repayment_details(view):
    with st.container(border=True):
        st.subheader("Repayment capacity")
        request = data(view, "loan_request")  # always shared: it is the application itself
        st.markdown("Loan asked for: " + words.rupees(request["amount"]) + " at " + str(request["rate"])
                    + "% a year for " + str(request["months"]) + " months. Monthly payment (EMI): "
                    + words.rupees(data(view, "new_emi")) + ".")
        profit_column, cash_column = st.columns(2)
        with profit_column:
            st.markdown("**DSCR from profit**")
            if available(view, "dscr", "detail"):
                st.metric("Times covered", data(view, "dscr")["value"])
                show_vouchers(data(view, "dscr"))
        with cash_column:
            st.markdown("**DSCR from cash**")
            if available(view, "cash_dscr", "detail"):
                st.metric("Times covered", data(view, "cash_dscr")["value"])
                show_vouchers(data(view, "cash_dscr"))
        show_profit_to_cash(view)


def show_profit_to_cash(view):
    st.markdown("**How profit turns into cash** (why the two DSCR numbers differ)")
    if available(view, "profit_to_cash", "detail"):
        table = data(view, "profit_to_cash")
        rows = []
        for row in table["rows"]:
            rows.append({"Line": row["label"], "Amount": words.rupees(row["value"])})
        rows.append({"Line": "= Operating profit", "Amount": words.rupees(table["operating_profit"]["value"])})
        st.table(rows, hide_index=True, alt="Cash from the business plus unpaid bills and stock gives operating profit")
        show_vouchers(table["operating_profit"])


def lender_drop_lines(facts):
    """The June and July facts in the lender's words (third person, full rupees)."""
    lines = ["June " + words.rupees(facts["june"]["value"]) + ", July " + words.rupees(facts["july"]["value"])
             + "; the other 10 months averaged " + words.rupees(facts["other_months_average"]["value"]) + "."]
    other_bills = str(facts["other_bills_lowest"]) + " to " + str(facts["other_bills_highest"])
    if facts["other_bills_lowest"] == facts["other_bills_highest"]:  # every other month had the same count
        other_bills = str(facts["other_bills_lowest"]) + " each"
    lines.append("Sales bills: " + str(facts["june_bills"]) + " in June, " + str(facts["july_bills"])
                 + " in July; other months " + other_bills + ".")
    customers = facts["customers"]
    lines.append(str(customers["bought_every_month"]) + " of " + str(customers["customers"])
                 + " customers bought in both months; " + str(customers["bought_less"]) + " bought less than usual.")
    if len(facts["price_changes"]) == 0:
        lines.append("Selling prices did not change during the year.")
    else:
        lines.append("Prices changed for: " + ", ".join(facts["price_changes"]) + ".")
    lines.append("August: " + words.rupees(facts["august"]["value"]) + ".")
    return lines


def show_sales_details(view):
    with st.container(border=True):
        st.subheader("Sales")
        if available(view, "sales", "detail"):
            sales = data(view, "sales")
            chart = {"Month": [], "Sales (lakh)": []}
            for month in sales["months"]:
                chart["Month"].append(words.month_text(month["month"], "en"))
                chart["Sales (lakh)"].append(words.in_lakh(month["value"]))
            st.bar_chart(chart, x="Month", y="Sales (lakh)", sort=False, height=240,
                         alt="Monthly sales in lakh: lowest in June and July, back up from August")
            st.markdown("12 months: " + words.rupees(sales["total"]["value"]) + " without GST")
            show_vouchers(sales["total"])
        st.markdown("**June and July**")
        if available(view, "sales_drop", "detail"):
            drop = data(view, "sales_drop")
            for line in lender_drop_lines(drop):
                st.markdown("- " + line)
            show_vouchers(drop["june"], "June sales: source vouchers")
            show_vouchers(drop["july"], "July sales: source vouchers")
        show_owner_statement(view)


def show_owner_statement(view):
    if available(view, "owner_reason", "detail"):
        reason = data(view, "owner_reason").strip()
        if reason == "":
            st.caption("The owner has not sent a reason.")
        else:
            show_statement(reason)


def show_debt_details(view):
    with st.container(border=True):
        st.subheader("Existing debt and dues")
        loan_column, dues_column = st.columns(2)
        with loan_column:
            st.markdown("**Term loan**")
            if available(view, "existing_loan", "detail"):
                loan = data(view, "existing_loan")
                st.metric("Left to repay", words.rupees(loan["left"]["value"]))
                show_vouchers(loan["left"])
                st.markdown("Next 12 months (principal + interest): " + words.rupees(loan["next_12"]["value"]))
                show_vouchers(loan["next_12"], "Next 12 months: source vouchers")
                st.markdown("Paid this year: principal " + words.rupees(loan["paid"]["principal"]["value"])
                            + ", interest " + words.rupees(loan["paid"]["interest"]["value"]))
                show_vouchers(loan["paid"]["principal"], "Principal paid: source vouchers")
                show_vouchers(loan["paid"]["interest"], "Interest paid: source vouchers")
        with dues_column:
            st.markdown("**Owed to suppliers**")
            if available(view, "suppliers_owed", "detail"):
                st.metric("Unpaid supplier bills", words.rupees(data(view, "suppliers_owed")["value"]))
                show_vouchers(data(view, "suppliers_owed"))
            st.markdown("**GST collected, not yet paid**")
            if available(view, "gst_owed", "detail"):
                st.metric("GST due", words.rupees(data(view, "gst_owed")["value"]))
                show_vouchers(data(view, "gst_owed"))


def show_top3_details(view):
    st.markdown("**Top 3 customers**")
    if available(view, "top3_customers", "detail"):
        rows = []
        for row in data(view, "top3_customers")["customers"]:
            rows.append({"Customer": row["customer"], "Sales": words.rupees(row["sales"]),
                         "Share": str(row["share"]) + "%"})
        st.table(rows, hide_index=True, alt="The three biggest customers and their share of sales")
        show_vouchers(data(view, "top3_customers")["share"], "Top 3 share: source vouchers")
        show_customer_vouchers(data(view, "top3_customers")["customers"], None, "sales bills")
    st.markdown("**How the top 3 pay**")
    if available(view, "top3_payment", "detail"):
        rows = []
        for row in data(view, "top3_payment"):
            rows.append({"Customer": row["customer"],
                         "Average days to pay": str(row["days_to_pay"]["value"]),  # text, so 42.9 not 42.9000
                         "Unpaid now": words.rupees(row["unpaid"]["value"]),
                         "Unpaid > " + str(metrics.SETTINGS["overdue_days"]) + " days": words.rupees(row["overdue"]["value"])})
        st.table(rows, hide_index=True, alt="How quickly the three biggest customers pay their bills")
        show_customer_vouchers(data(view, "top3_payment"), "days_to_pay", "bills and payments used for days to pay")


def unpaid_rows(unpaid):
    """Table rows for the unpaid bills of every customer."""
    rows = []
    for row in unpaid:
        last_paid = ""
        if row["last_receipt_date"] is not None:
            last_paid = words.date_text(row["last_receipt_date"], "en")
        rows.append({"Customer": row["customer"], "Unpaid": words.rupees(row["unpaid"]["value"]),
                     "Unpaid > " + str(metrics.SETTINGS["overdue_days"]) + " days": words.rupees(row["overdue"]["value"]),
                     "Bills": row["invoice_count"], "Oldest bill (days)": row["oldest_age_days"],
                     "Last payment": last_paid})
    return rows


def show_customer_details(view):
    with st.container(border=True):
        st.subheader("Customers")
        show_top3_details(view)
        owe_column, old_column = st.columns(2)
        with owe_column:
            if available(view, "customers_owe", "detail"):
                st.metric("Customers owe", words.rupees(data(view, "customers_owe")["value"]))
                show_vouchers(data(view, "customers_owe"))
        with old_column:
            if available(view, "overdue", "detail"):
                st.metric(item_label("overdue", "en"), words.rupees(data(view, "overdue")["value"]))
                show_vouchers(data(view, "overdue"))
        st.markdown("**Unpaid bills, customer by customer**")
        if available(view, "unpaid_by_customer", "detail"):
            st.table(unpaid_rows(data(view, "unpaid_by_customer")), hide_index=True,
                     alt="Money each customer still owes and how old their oldest bill is")
            show_customer_vouchers(data(view, "unpaid_by_customer"), "unpaid", "unpaid bills")


def show_bank_details(view):
    with st.container(border=True):
        st.subheader("Bank")
        bank_column, low_column = st.columns(2)
        with bank_column:
            if available(view, "bank", "detail"):
                st.metric("Bank balance on 30 Nov 2026", words.rupees(data(view, "bank")["value"]))
                show_vouchers(data(view, "bank"))
        with low_column:
            if available(view, "bank_low", "detail"):
                low = data(view, "bank_low")
                st.metric("Lowest balance", words.rupees(low["lowest"]["value"]))
                st.caption("On " + words.date_text(low["lowest"]["date"], "en") + ". Below zero on "
                           + str(low["below_zero"]["value"]) + " calendar days between "
                           + words.date_text(low["below_zero"]["first_date"], "en") + " and "
                           + words.date_text(low["below_zero"]["last_date"], "en") + ".")
                show_vouchers(low["lowest"], "Lowest day: source vouchers")
                show_vouchers(low["below_zero"], "Days below zero: source vouchers")
        st.markdown("**Balance after supplier and GST dues**")
        if available(view, "balance_after_dues", "detail"):
            after = data(view, "balance_after_dues")
            st.markdown(words.rupees(after["value"]) + ", while customers still owe "
                        + words.rupees(after["customers_owe"]["value"]) + " (not counted in it).")
            show_vouchers(after)


# %% Lender screen: warnings


def warning_text(key, facts):
    """The sentence for one raised warning, built from its facts."""
    if key == "warn_sunrise":
        parts = []
        for row in facts["customers"]:
            parts.append(row["customer"] + " has paid nothing since " + words.date_text(row["last_receipt_date"], "en")
                         + " but was sent " + str(row["bills_since"]) + " more bills; "
                         + words.rupees(row["unpaid"]) + " unpaid in total.")
        return " ".join(parts)
    if key == "warn_capital":
        return ("The capital account is in the name of " + facts["capital_name"] + "; the applicant is "
                + facts["applicant"] + ".")
    if key == "warn_missing_ledgers":
        plain_names = {"tax": "income tax", "drawing": "owner's drawings", "depreciation": "depreciation"}
        missing = []
        for word in facts["missing"]:
            missing.append(plain_names[word])
        return "No entries for: " + ", ".join(missing) + ". Profit is before all of these."
    if key == "warn_opening":
        bigger = "debits are bigger than credits"
        if facts["difference"] > 0:
            bigger = "credits are bigger than debits"
        return "Opening balances do not add up: " + bigger + " by " + words.rupees(abs(facts["difference"])) + "."
    return warning_text_more(key, facts)  # the other three checks are in the next function


def warning_text_more(key, facts):
    """Second half of warning_text (kept short so each function stays readable)."""
    if key == "warn_bank_below_zero":
        return ("The bank balance was below zero on " + str(facts["days"]) + " calendar days between "
                + words.date_text(facts["first_date"], "en") + " and " + words.date_text(facts["last_date"], "en")
                + "; lowest " + words.rupees(facts["lowest"]) + " on " + words.date_text(facts["lowest_date"], "en")
                + ". There is no overdraft ledger in the books.")
    if key == "warn_pc_granules":
        return ("Switch housing (PC) is " + str(facts["pc_share"]) + "% of sales, but no PC granules"
                " were bought this year.")
    if key == "warn_why_borrow":
        return ("There is " + words.rupees(facts["bank"]) + " in the bank, more than the "
                + words.rupees(facts["loan"]) + " loan asked for. Why borrow?")
    return ""  # not reached: every warning key is handled above


MASTER_WARNINGS = ["warn_capital", "warn_missing_ledgers", "warn_opening"]  # read from ledger masters


def show_warning_sources(key, facts):
    """Where one warning comes from: its vouchers, or the ledger masters when no voucher is involved."""
    if key == "warn_sunrise":
        show_customer_vouchers(facts["customers"], None, "bills sent after the last payment")
    elif "vouchers" in facts:
        show_vouchers(facts)
    elif key in MASTER_WARNINGS:
        st.caption("Source: the ledger masters (names and opening balances), not vouchers.")


def show_warnings(view):
    with st.container(border=True):
        st.subheader("Warnings")
        for key in sharing.WARNING_KEYS:
            heading = item_label(key, "en").replace("Check: ", "")  # 'Check: money in...' -> 'money in...'
            st.markdown("**" + heading[0].upper() + heading[1:] + "**")  # first letter as a capital
            if available(view, key, "warning"):
                facts = data(view, key)
                if facts["active"]:
                    st.warning(warning_text(key, facts))
                    show_warning_sources(key, facts)
                else:
                    st.success("No problem found.")
            if key == "warn_why_borrow" and view["items"]["balance_after_dues"]["shown"]:
                after = data(view, "balance_after_dues")
                st.caption("After supplier and GST dues the bank balance is " + lakh(after["value"])
                           + "; customers still owe " + lakh(after["customers_owe"]["value"]) + ".")


# %% Lender screen: what to ask the owner, and the decision

def record_decision(choice):
    """Store the credit officer's decision for this session."""
    st.session_state["decision"] = choice


def show_decision():
    with st.container(border=True):
        st.subheader("Decision")
        st.caption("A person decides. The AI assistant never makes or suggests this decision.")
        st.text_area("Conditions or notes", key="decision_notes", persist_state="session")  # kept on a screen switch
        with st.container(horizontal=True):
            for choice in ["Approve", "Approve with conditions", "Decline"]:
                st.button(choice, key="decide_" + choice, on_click=record_decision, args=(choice,))
        decision = st.session_state.get("decision")
        if decision == "Approve with conditions" and st.session_state.get("decision_notes", "").strip() == "":
            st.warning("Please write the conditions in the box above.")
        elif decision is not None:
            st.success("Decision recorded by the credit officer: " + decision)


# %% The lender screen


def lender_screen(view):
    st.title("Loan application: Shree Ganesh Polymers")
    shared_text = "nothing yet"
    if len(view["shared"]) > 0:
        shared_text = sharing.group_names(view["shared"])
    st.caption("Applicant: " + metrics.SETTINGS["applicant_name"] + ". Books from "
               + words.date_text(metrics.SETTINGS["period_start"], "en") + " to "
               + words.date_text(metrics.SETTINGS["period_end"], "en") + ". Shared by the owner: "
               + shared_text + ".")
    if view["names_hidden"]:
        st.caption("Customer names are not shared, so customers are shown as Customer 1, Customer 2 and so on.")
    show_lender_summary(view)
    with st.container(border=True):
        st.subheader("Ask the owner for")
        for line in sharing.ask_lines(view):
            st.markdown("- " + line)
    show_repayment_details(view)
    show_sales_details(view)
    show_debt_details(view)
    show_customer_details(view)
    show_bank_details(view)
    show_warnings(view)
    show_lender_assistant(view)
    show_decision()


# %% The AI assistant on both screens (assistant.py does the work; this only shows it)


def current_view(numbers):
    """What the lender sees right now: the same call as the lender screen makes."""
    return sharing.lender_view(numbers, sharing.shared_from_switches(st.session_state),
                               sharing.reason_for_lender(st.session_state))


def answer_state(view, language):
    """What an answer depends on besides the books: the switches, the reason tick and the language.
    Stored with each answer; if it changes, the old answer is removed (it could be out of date,
    or show data that is no longer shared)."""
    return {"shared": view["shared"], "reason_sent": sharing.item_is_sent(view, "owner_reason"),
            "language": language}


def side_inputs(side):
    """The language, the owner's numbers (owner side only) and the lender's view for one side."""
    numbers = load_numbers()
    view = current_view(numbers)
    if side == "lender":
        return "en", None, view  # English, and no full numbers: the lender path uses only the view
    return st.session_state.get("language", "en"), numbers, view


def ask_button(side, name):
    """A question button was clicked: store the fixed answer (no model) for this session."""
    language, numbers, view = side_inputs(side)
    result = assistant.button_answer(side, name, numbers, language, view)
    result["state"] = answer_state(view, language)
    st.session_state[side + "_answer"] = result


def ask_typed(side):
    """The Ask button: send the typed question to the assistant (the model picks a function)."""
    question = st.session_state.get(side + "_question", "").strip()
    if question == "":
        return
    language, numbers, view = side_inputs(side)
    result = assistant.typed_answer(question, side, numbers, language, view)
    result["state"] = answer_state(view, language)
    st.session_state[side + "_answer"] = result


def show_stored_answer(side, language, view):
    """Show the last answer, unless the switches, reason tick or language changed since."""
    result = st.session_state.get(side + "_answer")
    if result is None:
        return
    if result["state"] != answer_state(view, language):
        st.caption(assistant.text(side, "ai_answer_removed", language))
        return
    show_answer(result, side, language)


def show_answer_figures(rows, side, language):
    """Under every answer: the figures and voucher numbers from code, so a swapped number shows."""
    st.markdown("**" + assistant.text(side, "ai_figures", language) + "**")
    table = []
    for item in rows:
        table.append({assistant.text(side, "ai_col_figure", language): item["label"],
                      assistant.text(side, "ai_col_value", language): item["value"]})
    st.table(table, hide_index=True)
    with st.expander(assistant.text(side, "ai_vouchers", language)):
        for item in rows:
            if len(item["vouchers"]) > 0:
                st.caption(item["label"] + ": " + ", ".join(item["vouchers"]))


def show_answer(result, side, language):
    """One answer: its text as plain text, who wrote it, any note, then the figures."""
    with st.container(border=True):
        st.text(result["text"], wrap=True, width="stretch")  # plain text: the model cannot add Markdown
        if result["kind"] == "ai":
            st.caption(assistant.text(side, "ai_kind_ai", language))
        if result["kind"] == "template":
            st.caption(assistant.text(side, "ai_kind_template", language))
        if result["note"] != "":
            st.caption(result["note"])
        if len(result["rows"]) > 0:
            show_answer_figures(result["rows"], side, language)


def show_owner_assistant(numbers, language):
    with st.container(border=True):
        st.subheader(words.say("ai_heading", language))
        st.caption(words.say("ai_intro", language))
        for name in assistant.OWNER_BUTTONS:  # the owner's questions from the challenge brief
            st.button(words.say("ai_q_" + name, language), key="ask_owner_" + name, width="stretch",
                      on_click=ask_button, args=("owner", name))
        st.text_input(words.say("ai_type_label", language), key="owner_question")
        st.button(words.say("ai_ask", language), key="ask_owner_typed", on_click=ask_typed, args=("owner",))
        show_stored_answer("owner", language, current_view(numbers))


def show_lender_assistant(view):
    with st.container(border=True):
        st.subheader("Ask the assistant")
        st.caption("Answers use only the data the owner shared. Each answer lists its figures and vouchers. "
                   "The assistant never makes the lending decision.")
        with st.container(horizontal=True):
            for name in assistant.LENDER_BUTTONS:  # the lender's questions from the challenge brief
                st.button(assistant.LENDER_BUTTONS[name], key="ask_lender_" + name,
                          on_click=ask_button, args=("lender", name))
        st.text_input("Or type your own question", key="lender_question")
        st.button("Ask", key="ask_lender_typed", on_click=ask_typed, args=("lender",))
        show_stored_answer("lender", "en", view)


# %% Main: pick the screen

st.session_state.setdefault("requests", {})  # group -> 'waiting', 'shared' or 'declined'
numbers = load_numbers()
screen = st.segmented_control("Screen", ["owner", "lender"], default="owner", required=True,
                              format_func=screen_name, key="screen")
if screen == "owner":
    st.set_page_config(layout="centered")  # narrow: made for a phone
    owner_screen(numbers)
else:
    st.set_page_config(layout="wide")  # wide: made for a desktop
    shared = sharing.shared_from_switches(st.session_state)
    lender_screen(sharing.lender_view(numbers, shared, sharing.reason_for_lender(st.session_state)))
