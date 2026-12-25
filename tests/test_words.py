# tests/test_words.py
# Checks the sentences and the number and date helpers in words.py.

# %% Imports
import words

# %% Every sentence exists in every language, with the same {placeholders}


def test_every_sentence_in_every_language():
    for key in words.TEXT:
        for language in words.LANGUAGES:
            assert language in words.TEXT[key], key + " is missing " + language
            assert words.TEXT[key][language].strip() != "", key + " is empty in " + language


def test_placeholders_match_english():
    # If Hindi used {amt} where English uses {amount}, .format() would crash on screen
    for key in words.TEXT:
        english = words.placeholders(words.TEXT[key]["en"])
        for language in words.LANGUAGES:
            assert words.placeholders(words.TEXT[key][language]) == english, key + " / " + language


def test_placeholders_helper():
    assert words.placeholders("{b} owes {a}") == ["a", "b"]
    assert words.placeholders("no names") == []


# %% Numbers and dates


def test_lakh():
    assert words.lakh(6690694.35, "en") == "₹66.91 lakh"
    assert words.lakh(6690694.35, "hi") == "₹66.91 लाख"
    assert words.lakh(98966.73, "en") == "₹0.99 lakh"
    assert words.lakh(4500000, "mr") == "₹45.00 लाख"
    assert words.lakh(-150000, "en") == "-₹1.50 lakh"  # minus before ₹, as in rupees()


def test_in_lakh():
    assert words.in_lakh(4676652.50) == 46.77


def test_dates():
    assert words.date_text("2026-09-01", "en") == "1 Sep 2026"
    assert words.date_text("2026-09-01", "hi") == "1 सितंबर 2026"
    assert words.date_text("2025-12-31", "mr") == "31 डिसेंबर 2025"
    assert words.month_text("2026-06", "en") == "Jun 2026"


def test_twelve_month_names():
    for language in words.LANGUAGES:
        assert len(words.MONTHS[language]) == 12


def test_say_falls_back_to_english():
    # A language we do not have shows English instead of crashing
    assert words.say("title", "ta") == words.TEXT["title"]["en"]
