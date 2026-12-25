# tests/test_app.py
# Runs the real app.py without a browser (Streamlit AppTest) and checks what the owner sees.
# AppTest cannot check phone layout or translation quality; those are checked by hand.

# %% Imports
import pytest
from streamlit.testing.v1 import AppTest

import assistant
import metrics
import sharing
import words

# %% Helpers


def start_app():
    """Run app.py once and return the test handle. 30 seconds allows for the first database build."""
    at = AppTest.from_file("../app.py", default_timeout=30)
    at.run()
    assert not at.exception
    return at


def metric_value(at, label):
    """The value shown in the metric with this label."""
    for metric in at.metric:
        if metric.label == label:
            return metric.value
    raise AssertionError("No metric called " + label)


def all_markdown(at):
    """Every markdown text on the screen, joined into one string."""
    text = ""
    for item in at.markdown:
        text = text + item.value + "\n"
    return text


@pytest.fixture(scope="module")
def numbers():
    """The same numbers the app uses, calculated directly."""
    import load_data
    conn = load_data.build_database(load_data.XML_PATH, ":memory:")
    result = metrics.all_numbers(conn)
    conn.close()
    return result


# %% Section 1: money


def test_owner_screen_shows_money():
    at = start_app()
    assert metric_value(at, "Money in the bank") == "₹66.91 lakh"
    assert metric_value(at, "Customers owe you") == "₹105.77 lakh"
    captions = ""
    for caption in at.caption:
        captions = captions + caption.value
    assert "₹12.36 lakh of what customers owe has been unpaid for more than 60 days." in captions


# %% Section 2: who to call first


def test_call_list_order_and_reasons():
    at = start_app()
    text = all_markdown(at)
    # Sunrise comes before Bharat Rail, and only Sunrise gets the 'still sending bills' line
    assert text.index("Sunrise Agro Equipment") < text.index("Bharat Rail Fabrication")
    assert "You have sent them 6 more bills since then." in text
    assert text.count("more bills since then") == 1
    assert "Last payment: 1 Sep 2026" in text
    # Sunrise's total owed is shown in the same line as its old part
    assert "Owes you ₹21.07 lakh in all, of which ₹10.27 lakh has been unpaid for more than 60 days" in text


def test_no_screen_text_says_late():
    # The books have no due dates, so no language may call a bill "late"
    for key in words.TEXT:
        assert "late" not in words.TEXT[key]["en"].lower(), key
        assert "देर" not in words.TEXT[key]["hi"], key
        assert "उशिर" not in words.TEXT[key]["mr"], key
        assert "उशीर" not in words.TEXT[key]["mr"], key


# %% Section 3: loan


def test_loan_default_values():
    at = start_app()
    assert metric_value(at, "Monthly payment for this loan") == "₹0.99 lakh"
    assert metric_value(at, "Your business brings in each month") == "₹4.84 lakh"
    assert metric_value(at, "Old loan payment (average, next 12 months)") == "₹1.18 lakh"
    assert metric_value(at, "Left each month after both loans") == "₹2.67 lakh"
    assert len(at.error) == 0
    captions = ""
    for caption in at.caption:
        captions = captions + caption.value
    assert ("This is an average over the year. Your bank balance was below zero on 39 days"
            " between 7 Jan 2026 and 27 Mar 2026.") in captions


def test_loan_sliders_change_the_payment(numbers):
    at = start_app()
    at.slider(key="loan_years").set_value(3).run()
    expected_emi = metrics.emi(4500000, metrics.SETTINGS["new_loan_rate"], 36)
    assert metric_value(at, "Monthly payment for this loan") == words.lakh(expected_emi, "en")


def test_loan_too_big_shows_a_warning(numbers):
    at = start_app()
    at.slider(key="loan_lakh").set_value(100)
    at.slider(key="loan_years").set_value(1)
    at.run()
    new_emi = metrics.emi(10000000, metrics.SETTINGS["new_loan_rate"], 12)
    left = metrics.cash_left_each_month(numbers["monthly_cash"]["value"],
                                        numbers["old_loan_monthly"]["value"], new_emi)
    assert left < 0
    assert len(at.error) == 1  # 'Not enough' message, in text, not only colour


# %% Section 4: sales drop (facts only)


def test_sales_drop_facts():
    at = start_app()
    text = all_markdown(at)
    assert "June sales were ₹46.77 lakh and July ₹47.51 lakh" in text
    assert "₹56.15 lakh" in text  # other 10 months average
    assert "the same as in every other month" in text
    assert "All 12 of your customers" in text
    assert "did not change all year" in text


def test_reason_box_starts_empty():
    # We never write a reason for the owner
    at = start_app()
    assert at.text_area(key="owner_reason").value == ""


# %% Section 5 and switching screens


def test_share_switches_start_off():
    at = start_app()
    assert len(at.toggle) == 7  # six share switches + "Send my reason to the lender"
    for group in sharing.GROUPS:
        assert at.toggle(key="share_" + group).value is False
    assert at.toggle(key="send_reason").value is False


def test_owner_choices_survive_a_trip_to_the_lender_screen():
    at = start_app()
    at.text_area(key="owner_reason").set_value("Test reason")
    at.toggle(key="share_sales").set_value(True)
    at.toggle(key="send_reason").set_value(True)
    at.run()
    at.get_by_key("screen").set_value("lender").run()
    at.get_by_key("screen").set_value("owner").run()
    assert at.text_area(key="owner_reason").value == "Test reason"
    assert at.toggle(key="share_sales").value is True
    assert at.toggle(key="send_reason").value is True
    assert not at.exception


# %% Languages


def test_hindi_and_marathi_run_without_errors():
    for language in ["hi", "mr"]:
        at = start_app()
        at.get_by_key("language").set_value(language).run()
        assert not at.exception
        assert at.title[0].value == words.TEXT["title"][language]
        assert metric_value(at, words.TEXT["bank_label"][language]) == words.lakh(6690694.35, language)


def test_assumptions_are_shown():
    at = start_app()
    text = all_markdown(at)
    assert "more than 60 days" in text
    assert "11.5% a year for 60 months" in text


# %% The owner's reason: sent only when he ticks it


def owner_with_reason(reason, shared):
    """Owner screen with this reason typed and these share switches on."""
    at = start_app()
    at.text_area(key="owner_reason").set_value(reason)
    for group in shared:
        at.toggle(key="share_" + group).set_value(True)
    at.run()
    return at


def plain_texts(at):
    """The values of every plain-text element (st.text) on the screen."""
    values = []
    for element in at.text:
        values.append(element.value)
    return values


def caption_text(at):
    """Every caption on the screen, joined into one string."""
    text = ""
    for item in at.caption:
        text = text + item.value + "\n"
    return text


def lender_sees(at):
    """Switch the same session to the lender screen and return its text."""
    at.get_by_key("screen").set_value("lender").run()
    return screen_text(at)


def test_reason_is_not_sent_until_ticked():
    at = owner_with_reason("Two buyers paused orders", sharing.GROUPS)
    assert words.TEXT["send_reason_off"]["en"] in caption_text(at)
    text = lender_sees(at)
    assert "Two buyers paused orders" not in text
    assert "The owner has not sent a reason." in text


def test_ticked_reason_shows_the_exact_text_to_both():
    reason = "Sunrise *paused* orders in June"  # names shared, so the name may go
    at = owner_with_reason(reason, sharing.GROUPS)
    at.toggle(key="send_reason").set_value(True).run()
    assert plain_texts(at) == [reason]  # the owner sees exactly what will be sent, as plain text
    assert words.TEXT["send_reason_check"]["en"] in caption_text(at)  # please check for names
    lender_sees(at)
    assert plain_texts(at) == [reason]  # the lender gets exactly the same words


def test_name_in_reason_stops_sending_until_removed():
    at = owner_with_reason("sunrise stopped buying", all_groups_except("customer_names"))
    at.toggle(key="send_reason").set_value(True).run()
    assert "Sunrise" in at.error[0].value and plain_texts(at) == []  # warned, nothing to send
    assert "stopped buying" not in lender_sees(at)
    at.get_by_key("screen").set_value("owner").run()
    at.text_area(key="owner_reason").set_value("One big buyer stopped buying").run()  # he removes it
    assert len(at.error) == 0
    assert plain_texts(at) == ["One big buyer stopped buying"]
    lender_sees(at)
    assert plain_texts(at) == ["One big buyer stopped buying"]


def test_ticked_reason_without_sales_waits():
    at = owner_with_reason("Two buyers paused orders", all_groups_except("sales"))
    at.toggle(key="send_reason").set_value(True).run()
    assert at.warning[-1].value == words.TEXT["send_reason_needs_sales"]["en"]


# %% Lender screen: helpers

CUSTOMER_NAMES = [
    "Ashoka Auto Components Pvt Ltd", "Bharat Rail Fabrication", "Deccan Engineering Works",
    "Indus Medical Devices", "Kaveri Pumps Pvt Ltd", "Meridian Packaging LLP",
    "Nordwind Appliances India", "Orbit Toys Pvt Ltd", "Prakash Home Products",
    "Sai Krupa Traders", "Sunrise Agro Equipment", "Vimal Electricals",
]


def lender_app(shared, reason="", send=True):
    """Run the app with these switches on, then open the lender screen.
    send is the owner's 'Send my reason to the lender' tick."""
    at = AppTest.from_file("../app.py", default_timeout=30)
    for group in sharing.GROUPS:
        at.session_state["share_" + group] = group in shared
    at.session_state["owner_reason"] = reason
    at.session_state["send_reason"] = send
    at.run()
    at.get_by_key("screen").set_value("lender").run()
    assert not at.exception
    return at


def screen_text(at):
    """Every piece of text on the screen, joined into one string."""
    parts = []
    for element in list(at.title) + list(at.subheader) + list(at.markdown) + list(at.caption):
        parts.append(str(element.value))
    for element in list(at.info) + list(at.warning) + list(at.success) + list(at.error):
        parts.append(str(element.value))
        parts.append(str(element.proto.title))
    for metric in at.metric:
        parts.append(metric.label + " " + str(metric.value))
    for table in at.table:
        parts.append(table.value.to_string())  # table.value is a pandas table
    for expander in at.expander:
        parts.append(expander.label)
    for element in at.text:  # plain text: the owner's statement and assistant answers
        parts.append(element.value)
    return "\n".join(parts)


def formats(amount):
    """The ways an amount can be written on our screens: one secret, several spellings."""
    return [words.rupees(amount), words.lakh(amount, "en")]


# What must never appear when a group is off (values from metrics, checked in test_metrics.py).
# Each secret is a list of spellings: when the group is off NONE may appear; when it is on, at
# least one must appear (that proves the test can really see the value).
SECRETS = {
    "sales": [formats(65578062.50), formats(4676652.50), formats(4751200.00), formats(5464838.54),
              ["47.9%"], ["28.4%"], ["4.86"], formats(486148.08), formats(14427015.50)],
    "unpaid_invoices": [formats(10577473.39), formats(1236267.12), formats(3512029.28),
                        formats(2106569.04), formats(2692516.99), formats(486148.08)],
    "existing_loan": [formats(1480000.00), formats(1420625.00), formats(1320000.00), formats(252426.00),
                      ["4.86"], ["2.23"], formats(486148.08), formats(2692516.99)],
    "costs_profit": [formats(12672006.50), formats(279590.00), ["4.86"], ["Rajesh Mehta"], ["16,58,600"],
                     formats(486148.08), formats(2692516.99), ["28.4%"]],
    "bank_balance": [formats(6690694.35), formats(-1403433.16), ["39 calendar days"], ["2.23"],
                     formats(2692516.99), formats(486148.08), formats(5813120.35)],
    "customer_names": [],
}
for customer in CUSTOMER_NAMES:
    SECRETS["customer_names"].append([customer])


def any_spelling_in(spellings, text):
    """True if at least one spelling of a secret is in the text."""
    for spelling in spellings:
        if spelling in text:
            return True
    return False


def all_groups_except(group):
    groups = []
    for name in sharing.GROUPS:
        if name != group:
            groups.append(name)
    return groups


# %% Lender screen: the sharing rules hold on the real screen


def test_lender_everything_shared_shows_real_numbers():
    at = lender_app(sharing.GROUPS)
    text = screen_text(at)
    for group in SECRETS:
        for spellings in SECRETS[group]:
            if spellings[0] == "Sai Krupa Traders":
                continue  # owes nothing and is not top 3, so it is never on the lender screen
            assert any_spelling_in(spellings, text), "expected to see " + spellings[0]  # the test can see it
    assert len(at.get("vega_lite_chart")) == 1  # the sales chart


def test_each_switch_off_hides_its_values():
    for group in sharing.GROUPS:
        at = lender_app(all_groups_except(group))
        text = screen_text(at)
        for spellings in SECRETS[group]:
            assert not any_spelling_in(spellings, text), group + " is off but the screen shows " + spellings[0]
        assert "Not shared" in text


def test_sales_off_hides_the_chart():
    at = lender_app(all_groups_except("sales"))
    assert len(at.get("vega_lite_chart")) == 0


def test_nothing_shared_shows_only_the_application():
    at = lender_app([])
    text = screen_text(at)
    assert "₹45,00,000.00" in text and "₹98,966.73" in text  # the application and its EMI
    for group in SECRETS:
        for spellings in SECRETS[group]:
            assert not any_spelling_in(spellings, text), spellings[0]


def test_names_off_shows_customer_numbers_everywhere():
    at = lender_app(all_groups_except("customer_names"), reason="Sunrise Agro Equipment stopped orders")
    text = screen_text(at)
    for name in CUSTOMER_NAMES:
        assert name not in text, name
    assert "Customer 11 has paid nothing since 1 Sep 2026" in text
    assert "stopped orders" not in text  # his text names a customer, so it is not sent at all
    assert "The owner has not sent a reason." in text


# %% Lender screen: owner's statement, warnings, decision


def test_owner_statement_is_labelled():
    at = lender_app(["sales"], reason="Test reason")
    assert plain_texts(at) == ["Test reason"]
    assert "**Owner's statement (his own words, not checked against the books)**" in all_markdown(at)


def test_owner_statement_is_plain_text_not_markdown():
    reason = "**Bold?** [a link](http://x.example) <b>html</b>\nsecond line"
    at = lender_app(["sales"], reason=reason)
    assert plain_texts(at) == [reason]  # kept exactly, shown by st.text (no Markdown, no HTML)
    assert at.text[0].proto.wrap is True  # long lines wrap on a phone
    assert "a link" not in all_markdown(at)


def test_all_seven_warnings_when_everything_is_shared():
    at = lender_app(sharing.GROUPS)
    assert len(at.warning) == 8  # the 7 warnings + the list of raised warnings at the top of the summary
    assert at.warning[0].value.startswith("Warnings raised: Customers not paying but still sent goods; ")
    text = screen_text(at)
    assert "The capital account is in the name of Rajesh Mehta; the applicant is Mr. Kulkarni." in text
    assert "debits are bigger than credits by ₹16,58,600.00" in text
    assert "No entries for: income tax, owner's drawings, depreciation." in text
    assert "Warnings raised 7 in 7 checks run" in text


def test_every_number_opens_to_its_vouchers():
    at = lender_app(sharing.GROUPS)
    labels = []
    for expander in at.expander:
        labels.append(expander.label)
    text = "\n".join(labels)
    for start in ["Next 12 months: source vouchers", "Principal paid", "Interest paid", "Top 3 share",
                  "Lowest day", "Days below zero", "June sales", "July sales"]:
        assert start in text, start
    assert "Sunrise Agro Equipment: unpaid bills (8)" in text  # one fold-out per customer
    assert "Sunrise Agro Equipment: bills sent after the last payment" in text  # the warning
    assert "Source: the ledger masters" in screen_text(at)  # warnings that have no vouchers


def test_decision_notes_survive_a_screen_switch():
    at = lender_app(sharing.GROUPS)
    at.text_area(key="decision_notes").input("Quotation needed").run()
    at.get_by_key("screen").set_value("owner").run()
    at.get_by_key("screen").set_value("lender").run()
    assert at.text_area(key="decision_notes").value == "Quotation needed"


def test_decision_is_recorded_by_a_person():
    at = lender_app(sharing.GROUPS)
    at.button(key="decide_Decline").click().run()
    assert at.success[-1].value == "Decision recorded by the credit officer: Decline"
    at.button(key="decide_Approve with conditions").click().run()
    assert len(at.warning) == 9  # summary list + 7 warnings + 'please write the conditions'


# %% Requests: lender asks, owner decides


def test_request_reaches_the_owner_and_can_be_shared():
    at = lender_app([])
    at.button(key="request_detail_bank").click().run()  # lender asks for the bank balance
    assert "Bank balance: requested, waiting for the owner" in screen_text(at)
    at.get_by_key("screen").set_value("owner").run()
    assert at.warning[0].value == words.TEXT["request_notice"]["en"]  # notice at the top
    at.button(key="grant_bank_balance").click().run()  # owner shares it
    assert at.toggle(key="share_bank_balance").value is True
    at.get_by_key("screen").set_value("lender").run()
    assert "₹66,90,694.35" in screen_text(at)


def test_request_does_not_switch_anything_on():
    at = lender_app([])
    at.button(key="request_detail_bank").click().run()
    assert at.session_state["share_bank_balance"] is False  # only the owner can switch it on
    assert "₹66,90,694.35" not in screen_text(at)


def test_request_can_be_declined():
    at = lender_app([])
    at.button(key="request_detail_bank").click().run()
    at.get_by_key("screen").set_value("owner").run()
    at.button(key="decline_bank_balance").click().run()
    assert at.toggle(key="share_bank_balance").value is False
    at.get_by_key("screen").set_value("lender").run()
    text = screen_text(at)
    assert "Bank balance: owner said not now" in text
    assert "₹66,90,694.35" not in text


# %% Owner preview uses the same sharing function


def test_owner_preview_matches_switches():
    at = start_app()
    text = all_markdown(at)
    assert "The lender will see:** Loan asked for; Monthly payment of the new loan" in text
    at.toggle(key="share_bank_balance").set_value(True).run()
    text = all_markdown(at)
    assert "Money in the bank" in text.split("will not see")[0]  # now in the 'will see' part


# %% The assistant on both screens (a fake model; tests/conftest.py blocks the real API)

REPLIES = []  # what the fake model will say, in order


def fake_make_model():
    return {"client": None, "name": "fake-model"}


def fake_call_model(model, prompt, choices):
    return REPLIES.pop(0)  # the next scripted reply


def use_fake_model(monkeypatch, replies):
    REPLIES.clear()
    REPLIES.extend(replies)
    monkeypatch.setattr(assistant, "make_model", fake_make_model)
    monkeypatch.setattr(assistant, "call_model", fake_call_model)


def table_text(at):
    """Every table on the screen as text."""
    text = ""
    for table in at.table:
        text = text + table.value.to_string() + "\n"
    return text


def test_owner_question_button_shows_fixed_answer_and_figures():
    at = start_app()
    at.button(key="ask_owner_who_owes").click().run()
    assert plain_texts(at) == ["Customers owe you ₹105.77 lakh. Call Sunrise Agro Equipment first: "
                               "₹10.27 lakh of it has been unpaid for more than 60 days."]
    assert words.TEXT["ai_kind_template"]["en"] in caption_text(at)
    assert "₹21.07 lakh" in table_text(at)  # Sunrise's total, from code, under the answer
    assert "SGP/2608/0186" in caption_text(at)  # an overdue voucher in the fold-out


def test_typed_question_without_a_key_says_so():
    at = start_app()
    at.text_input(key="owner_question").set_value("Who owes me?")
    at.button(key="ask_owner_typed").click().run()
    assert plain_texts(at) == [words.TEXT["ai_offline"]["en"]]


def test_lender_typed_question_shows_ai_answer_with_figures(monkeypatch):
    use_fake_model(monkeypatch, ["bank", "The bank balance at the end is ₹66,90,694.35."])
    at = lender_app(sharing.GROUPS)
    at.text_input(key="lender_question").set_value("How much is in the bank?")
    at.button(key="ask_lender_typed").click().run()
    assert "The bank balance at the end is ₹66,90,694.35." in plain_texts(at)
    assert words.TEXT["ai_kind_ai"]["en"] in caption_text(at)
    assert "-₹14,03,433.16" in table_text(at)  # the lowest balance, from code
    assert "PY-0029" in caption_text(at)  # the voucher of the lowest day


def test_hindi_owner_ai_answer(monkeypatch):
    hindi = "आपके बैंक में ₹66.91 लाख है।"
    use_fake_model(monkeypatch, ["bank", hindi])
    at = start_app()
    at.get_by_key("language").set_value("hi").run()
    at.text_input(key="owner_question").set_value("बैंक में कितना है?")
    at.button(key="ask_owner_typed").click().run()
    assert plain_texts(at) == [hindi]
    assert words.TEXT["ai_kind_ai"]["hi"] in caption_text(at)


def test_devanagari_digits_on_screen_fall_back_to_the_fixed_answer(monkeypatch):
    use_fake_model(monkeypatch, ["bank", "तुमच्या बँकेत ₹६६.९१ लाख आहेत."])
    at = start_app()
    at.get_by_key("language").set_value("mr").run()
    at.text_input(key="owner_question").set_value("बँकेत किती?")
    at.button(key="ask_owner_typed").click().run()
    assert plain_texts(at)[0].startswith("तुमच्या बँकेत ₹66.91 लाख आहेत.")  # the fixed Marathi answer
    assert words.TEXT["ai_note_digits"]["mr"] in caption_text(at)


def test_lender_answer_is_removed_when_sharing_changes():
    at = lender_app(sharing.GROUPS)
    at.button(key="ask_lender_revenue").click().run()
    assert "Monthly sales averaged ₹54,64,838.54" in screen_text(at)
    at.get_by_key("screen").set_value("owner").run()
    at.toggle(key="share_sales").set_value(False).run()  # the owner stops sharing sales
    at.get_by_key("screen").set_value("lender").run()
    assert "Monthly sales averaged" not in screen_text(at)
    assert "The owner changed what is shared" in caption_text(at)


def test_owner_answer_is_removed_when_his_switches_change():
    at = start_app()
    at.button(key="ask_owner_what_to_share").click().run()
    assert "the lender sees 2 of" in plain_texts(at)[0]
    at.toggle(key="share_sales").set_value(True).run()  # he shares more
    assert plain_texts(at) == []  # the old answer ('2 of ...') is gone
    assert words.TEXT["ai_answer_removed"]["en"] in caption_text(at)


def test_owner_answer_is_removed_when_the_language_changes():
    at = start_app()
    at.button(key="ask_owner_who_owes").click().run()
    at.get_by_key("language").set_value("hi").run()
    assert plain_texts(at) == []  # no English answer under Hindi captions
    assert words.TEXT["ai_answer_removed"]["hi"] in caption_text(at)


def test_lender_answer_is_removed_when_names_are_switched_off():
    at = lender_app(sharing.GROUPS)
    at.button(key="ask_lender_top3").click().run()
    assert "Ashoka Auto Components Pvt Ltd" in screen_text(at)
    at.get_by_key("screen").set_value("owner").run()
    at.toggle(key="share_customer_names").set_value(False).run()
    at.get_by_key("screen").set_value("lender").run()
    for name in CUSTOMER_NAMES:
        assert name not in screen_text(at), name


def test_lender_screen_fixes_before_submission():
    at = lender_app(sharing.GROUPS)
    text = screen_text(at)
    assert "other months 22 each." in text  # not "22 to 22"
    assert "42.9" in table_text(at) and "42.9000" not in table_text(at)  # days to pay, as calculated
    assert "Do opening balances add up?" in all_markdown(at)  # a question, not a claim
    assert "Opening balances add up" not in all_markdown(at)

