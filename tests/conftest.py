# tests/conftest.py
# pytest runs this before every test. It makes sure no test can ever call the real Gemini API,
# even if a real key is in .env: by default there is "no key", and calling the model fails loudly.
# Tests that need the AI replace these two functions with a fake model of their own.

# %% Imports
import pytest

import assistant


def no_model():
    """Stands in for assistant.make_model(): behave as if there is no API key."""
    return None


def no_real_calls(model, prompt, choices):
    """Stands in for assistant.call_model(): a test reaching the real API is a mistake."""
    raise AssertionError("A test tried to call the real model")


@pytest.fixture(autouse=True)  # autouse: used by every test without asking for it
def block_real_model(monkeypatch):
    monkeypatch.setattr(assistant, "make_model", no_model)
    monkeypatch.setattr(assistant, "call_model", no_real_calls)
