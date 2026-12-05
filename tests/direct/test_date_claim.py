"""Direct-mode tests for DateClaim. No network, no Studio: the GenVM runs in memory.

ASCII only.
"""

import pytest

PROMPT = r"(?s).*the sentences that state a calendar date.*"


def _run(direct_deploy, label="filings"):
    return direct_deploy("contracts/date_claim.py", label)


def _say(*sentences):
    return '{"sentences": [' + ", ".join(str(item) for item in sentences) + "]}"


# ------------------------------------------------------------------- the calendar
def test_a_right_weekday_is_sound(direct_vm, direct_deploy):
    """4 March 2026 was a Wednesday."""
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Delivered on Wednesday, 4 March 2026 to the site office."

    assert gate.check("s1c", text) == "SOUND"
    assert gate.claims_of("s1c") == "s1=2026-03-04|wednesday|wednesday"
    assert gate.date_of("s1c", 1) == "2026-03-04"
    assert gate.claimed_of("s1c", 1) == "wednesday"
    assert gate.actual_of("s1c", 1) == "wednesday"
    assert gate.wrong_of("s1c") == ""
    assert gate.is_sound("s1c") is True


def test_a_wrong_weekday_names_both_days(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Delivered on Monday, 4 March 2026 to the site office."

    assert gate.check("s2c", text) == "WRONG_DAY"
    assert gate.wrong_of("s2c") == "s1"
    assert gate.claimed_of("s2c", 1) == "monday"
    assert gate.actual_of("s2c", 1) == "wednesday"
    assert gate.counts_of("s2c") == "1,1"
    assert gate.is_sound("s2c") is False


def test_an_abbreviated_weekday_is_read(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Signed on Wed 4 March 2026 in Berlin."

    assert gate.check("s3c", text) == "SOUND"
    assert gate.claimed_of("s3c", 1) == "wednesday"


def test_a_date_that_does_not_exist_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The parties signed on 31 April 2026 in Berlin."

    assert gate.check("s4c", text) == "NO_SUCH_DATE"
    assert gate.bad_of("s4c") == "s1"
    assert gate.date_of("s4c", 1) == "2026-04-31"
    assert gate.actual_of("s4c", 1) == "invalid"
    assert gate.is_sound("s4c") is False


def test_a_leap_day_is_real_in_a_leap_year(direct_vm, direct_deploy):
    """29 February 2024 was a Thursday."""
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The filing was lodged on Thursday, 29 February 2024."

    assert gate.check("s5c", text) == "SOUND"
    assert gate.actual_of("s5c", 1) == "thursday"


def test_a_leap_day_is_impossible_in_a_common_year(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The filing was lodged on 29 February 2026 at noon."

    assert gate.check("s6c", text) == "NO_SUCH_DATE"
    assert gate.bad_of("s6c") == "s1"


def test_an_iso_date_is_read(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The report dated 2026-03-04 was filed with the regulator."

    assert gate.check("s7c", text) == "SOUND"
    assert gate.date_of("s7c", 1) == "2026-03-04"
    assert gate.claimed_of("s7c", 1) == ""


def test_a_month_first_date_is_read(direct_vm, direct_deploy):
    """March 4, 2026 was a Wednesday, so Tuesday is wrong."""
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Notice was given on Tuesday, March 4, 2026 in writing."

    assert gate.check("s8c", text) == "WRONG_DAY"
    assert gate.date_of("s8c", 1) == "2026-03-04"
    assert gate.actual_of("s8c", 1) == "wednesday"


def test_a_date_without_a_weekday_is_checked_for_existence_only(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The invoice is dated 30 February 2026 and is payable at once."

    assert gate.check("s9c", text) == "NO_SUCH_DATE"
    assert gate.bad_of("s9c") == "s1"
    assert gate.date_of("s9c", 1) == "2026-02-30"


def test_an_impossible_date_outranks_a_wrong_weekday(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))
    text = (
        "Delivered on Monday, 4 March 2026 to the site office. "
        "The warranty runs from 31 April 2026 for one year."
    )

    assert gate.check("s10c", text) == "NO_SUCH_DATE"
    assert gate.wrong_of("s10c") == "s1"
    assert gate.bad_of("s10c") == "s2"
    assert gate.counts_of("s10c") == "2,2"


def test_two_sound_dates_are_both_checked(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))
    text = (
        "The contract was signed on Wednesday, 4 March 2026. "
        "The first delivery is due on Monday, 9 March 2026."
    )

    assert gate.check("s11c", text) == "SOUND"
    assert gate.counts_of("s11c") == "2,2"
    assert gate.claimed_of("s11c", 2) == "monday"
    assert gate.actual_of("s11c", 2) == "monday"


# ------------------------------------------------------------------- the silence
def test_a_duration_is_not_a_calendar_date(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Notice must be given within 30 days of the breach."

    assert gate.check("n1c", text) == "NO_DATES"
    assert gate.counts_of("n1c") == "0,1"
    assert gate.is_sound("n1c") is False


def test_a_numeric_date_without_separators_is_not_guessed_at(direct_vm, direct_deploy):
    """4/3/2026 could be April or March; the contract says nothing instead of guessing."""
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "Filed on 4/3/2026 with the registrar of the district."

    assert gate.check("n2c", text) == "NO_DATES"
    assert gate.date_of("n2c", 1) == ""


def test_a_year_alone_is_not_a_date(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    text = "The programme was reviewed in 2026 by the steering board."

    assert gate.check("n3c", text) == "NO_DATES"
    assert gate.counts_of("n3c") == "0,1"


def test_a_named_sentence_without_a_date_is_not_counted(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1, 2))
    text = (
        "Delivered on Wednesday, 4 March 2026 to the site office. "
        "The site manager signed the receipt at the gate."
    )

    assert gate.check("n4c", text) == "SOUND"
    assert gate.counts_of("n4c") == "1,2"


def test_an_empty_reading_is_no_dates(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say())

    assert gate.check("n5c", "Nothing here carries a calendar date at all.") == "NO_DATES"
    assert gate.counts_of("n5c") == "0,0"
    assert gate.is_sound("n5c") is False


# ---------------------------------------------------------------- unusable reads
def test_prose_instead_of_numbers_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, "The second sentence carries the delivery date.")

    assert gate.check("u1c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"
    assert gate.is_sound("u1c") is False
    assert gate.counts_of("u1c") == "0,0"


def test_a_payload_without_sentences_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"dates": [1]}')

    assert gate.check("u2c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"


def test_a_sentence_number_as_text_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"sentences": ["1"]}')

    assert gate.check("u3c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"


def test_a_sentence_number_of_zero_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(0))

    assert gate.check("u4c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"


def test_a_sentence_outside_the_document_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(7))

    assert gate.check("u5c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"


def test_a_true_value_instead_of_a_number_is_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, '{"sentences": [true]}')

    assert gate.check("u6c", "Delivered on Wednesday, 4 March 2026.") == "UNUSABLE"


# -------------------------------------------------------------------- validator
def test_validator_agrees_on_the_derived_signal(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v1c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator() is True


def test_validator_rejects_a_sentence_the_leader_invented(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v2c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator(leader_result={"signal": "OK:s1+s2"}) is False


def test_validator_rejects_a_reading_reported_as_unusable(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v3c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator(leader_result={"signal": "UNUSABLE"}) is False


def test_validator_rejects_a_broken_reading_reported_as_good(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, "The document carries one delivery date.")
    gate.check("v4c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator(leader_result={"signal": "OK:s1"}) is False


def test_validator_rejects_a_payload_without_a_signal(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v5c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator(leader_result={"sentences": "s1"}) is False


def test_validator_rejects_a_leader_that_errored(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("v6c", "Delivered on Wednesday, 4 March 2026.")

    assert direct_vm.run_validator(leader_error=RuntimeError("boom")) is False


# --------------------------------------------------------------------- refusals
def test_an_unknown_case_fails_closed(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    assert gate.is_sound("never-seen") is False
    assert gate.verdict_of("never-seen") == ""
    assert gate.date_of("never-seen", 1) == ""
    assert gate.claims_of("never-seen") == ""


def test_a_case_is_checked_once(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("x1c", "Delivered on Wednesday, 4 March 2026.")
    with direct_vm.expect_revert("CASE_EXISTS"):
        gate.check("x1c", "Delivered on Wednesday, 4 March 2026.")


def test_a_case_id_with_spaces_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("BAD_CASE_ID"):
        gate.check("bad id", "Delivered on Wednesday, 4 March 2026.")


def test_a_short_document_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("BAD_TEXT"):
        gate.check("x2c", "too short")


def test_a_document_with_no_words_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    with direct_vm.expect_revert("NO_UNITS"):
        gate.check("x3c", "." * 24)


def test_a_document_with_too_many_sentences_is_refused(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    pieces = []
    for index in range(61):
        pieces.append("Item " + str(index) + " was noted in the review.")
    with direct_vm.expect_revert("TOO_MANY_UNITS"):
        gate.check("x4c", " ".join(pieces))


# ----------------------------------------------------------------------- views
def test_the_views_describe_the_deployment(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    assert gate.site_name() == "filings"
    assert gate.case_count() == 0
    assert gate.config() == "filings|0 cases"


def test_the_sentences_are_readable_after_the_check(direct_vm, direct_deploy):
    gate = _run(direct_deploy)
    direct_vm.mock_llm(PROMPT, _say(1))
    gate.check("y1c", "Delivered on Wednesday, 4 March 2026 to the site office.")

    assert gate.unit_count_of("y1c") == 1
    assert gate.unit_text("y1c", 1) == (
        "delivered on wednesday, 4 march 2026 to the site office"
    )
    assert gate.unit_text("y1c", 2) == ""
    assert gate.case_count() == 1
    assert gate.config() == "filings|1 cases"


def test_a_short_site_label_is_refused(direct_vm, direct_deploy):
    with pytest.raises(Exception, match="BAD_SITE_LABEL"):
        direct_deploy("contracts/date_claim.py", "ab")
