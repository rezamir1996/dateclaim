# DateClaim

The calendar is the witness. One question, asked about one document and nothing else:

        do the dates in this text agree with the calendar?

    document  ->  contract numbers the sentences
              ->  model names the sentences that state a date
              ->  code reads the date, checks it exists, computes the weekday
              ->  SOUND | WRONG_DAY | NO_SUCH_DATE | NO_DATES | UNUSABLE

## Why that matters

A date is the cheapest thing in a document to invent and the most expensive to check. "Monday,
4 March 2026." "Delivered on 29 February 2026." "Notice given on Friday, 31 April." Every one
of those reads fluently and every one is impossible: 4 March 2026 was a Wednesday, 2026 has no
29 February, and April has thirty days. A careless or fabricated timestamp passes every reader
who is not holding a calendar, and a payout, escrow or diligence contract that treats the
document as dated evidence inherits the mistake.

This contract holds the calendar. The verdict never comes from a model: the weekday is
computed by integer arithmetic in code, in every node, in every language, the same way.

    verdict_of("d1")  ->  WRONG_DAY
    claimed_of("d1", 1)  ->  monday
    actual_of("d1", 1)   ->  wednesday

## Live on Studio

    contract       0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536
    explorer       https://explorer-studio.genlayer.com/address/0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536
    deploy tx      0x26eb30f9aac039d29d33124d18fce272d215012d117c0feab44309808bb86cd1
    owner          0x74b60694EfBBCF6B5F78240Ed61139282b4C17A9
    site_label     filings

Two cases were checked, one with a wrong weekday and one with a date that does not exist:

| case | what the document states | verdict | claims | wrong | bad | is_sound |
| --- | --- | --- | --- | --- | --- | --- |
| `d1` | `Delivered on Monday, 4 March 2026` | `WRONG_DAY` | `s1=2026-03-04\|monday\|wednesday` | `s1` | `` | `false` |
| `d2` | `signed on 31 April 2026` | `NO_SUCH_DATE` | `s1=2026-04-31\|\|invalid` | `` | `s1` | `false` |

`is_sound` also returns `false` for a case id that was never registered.

## What is deterministic and what is not

The model answers one narrow question: *which numbered sentences state a calendar date?* It
never sees the words SOUND, WRONG_DAY or NO_SUCH_DATE, never produces a date, and never decides
whether a date is real. Everything after the agreed reading is contract code:

1. `_units` splits the text into numbered sentences, keeping case and punctuation because a
   date has to be read as written. A document the contract cannot number in full is refused,
   never trimmed.
2. `_scan` reads a date out of one sentence in the three forms the contract understands:
   `4 March 2026`, `March 4, 2026`, `2026-03-04`. It also picks up the weekday if the sentence
   names one, full word or three-letter abbreviation.
3. `_real` refuses a month outside 1-12, a day beyond the length of that month, and 29 February
   in a year that is not a leap year.
4. `_weekday` is a Sakamoto variant over pure integers: the same date gives the same weekday on
   every node, with no locale, no timezone and no library.
5. A stated weekday is compared with the computed one, and both are stored. A reader can check
   the verdict by hand from `claims_of` alone.
6. An impossible date outranks a wrong weekday, which outranks everything else.

The compared value between validators is the contract's own print of the reading, `s1`, never
free text, so a re-worded sentence cannot split a vote.

## The verdicts

    SOUND         every date checked is real, and every stated weekday matches it
    WRONG_DAY     a real date carries a weekday that belongs to a different day
    NO_SUCH_DATE  a date that does not exist (31 April, 29 February 2027)
    NO_DATES      the sentences named held no date the contract understands
    UNUSABLE      the reading could not be turned into sentence numbers

`NO_DATES` is the designed neutral branch: a document that carried no readable date has not
been certified, it has said nothing to certify, and `is_sound` stays false. `counts_of` prints
`<dates checked>,<sentences named>` so the difference between "checked and sound" and "nothing
there to check" is visible at a glance.

## Usage

    check(case_id, text)

    text  "Delivered on Monday, 4 March 2026 to the site office."

Views, all read-only: `config`, `site_name`, `case_count`, `verdict_of`, `is_sound`,
`claims_of`, `wrong_of`, `bad_of`, `date_of`, `claimed_of`, `actual_of`, `counts_of`,
`unit_count_of`, `unit_text`, `text_of`.

A consumer reads one boolean: `is_sound(case_id)`. A contract that pays on a dated
certificate, or accepts a notice as timely, reads it first and refuses a document whose own
calendar does not hold.

## Refusals and limits

    BAD_SITE_LABEL     3-64 characters at deploy
    BAD_CASE_ID        letters, digits, dash, underscore, dot, 1-32 characters
    CASE_EXISTS        a case id is checked once and never overwritten
    BAD_TEXT           under 20 or over 4000 characters
    NO_UNITS           the text holds no words to split
    TOO_MANY_UNITS     more than 60 sentences

The limits are stated rather than hidden, because each one is a place where the contract says
nothing instead of guessing:

- only three date forms are read. `4/3/2026` is not checked, because it could be April or March;
- a sentence carrying several dates is checked on its first one;
- a date with no weekday beside it is checked for existing, not for matching;
- a duration such as "within 30 days" is not a calendar date and is not checked.

## Tests

37 direct-mode tests, no network: the GenVM runs in memory, the model is mocked.

    python3 -m venv .venv
    .venv/bin/pip install -r requirements-dev.txt
    .venv/bin/python scripts/prepare_test_sdk.py
    .venv/bin/pytest tests/direct -q

## Licence

MIT. One contract per week, category 52.
