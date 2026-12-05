# Evidence

Everything below was read back from Studio and from the chain, not copied from a screenshot.

    contract     0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536
    explorer     https://explorer-studio.genlayer.com/address/0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536
    owner        0x74b60694EfBBCF6B5F78240Ed61139282b4C17A9
    site_label   filings

## Transactions, in the order they happened

| # | what | tx hash | outcome |
| --- | --- | --- | --- |
| 1 | deploy, `filings` | `0x26eb30f9aac039d29d33124d18fce272d215012d117c0feab44309808bb86cd1` | FINALIZED, contract `0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536` |
| 2 | `check d1`, wrong weekday | `0x948bb493a748676440b3dd105af6efcbc90aaea768b589ac8a05f2c3301ac588` | FINALIZED, `WRONG_DAY` |
| 3 | `check d2`, impossible date | `0x54346996c8c0863d4cca3b79e0f1047bef2225243939ca540000a0491c71209e` | FINALIZED, `NO_SUCH_DATE` |

Three transactions is the whole lifecycle. The contract takes no configuration: no setup call,
no stored calendar, no parameters beyond a label. `check(case_id, text)` is the only write.

## State read back from 0x0b7b8c960267bdC54487FE75b7C8Ed49e0134536

    config()      'filings|2 cases'
    site_name()   'filings'
    case_count()  2

| view | `d1` | `d2` |
| --- | --- | --- |
| `verdict_of` | `WRONG_DAY` | `NO_SUCH_DATE` |
| `is_sound` | `False` | `False` |
| `claims_of` | `s1=2026-03-04\|monday\|wednesday` | `s1=2026-04-31\|\|invalid` |
| `wrong_of` | `s1` | `` |
| `bad_of` | `` | `s1` |
| `counts_of` | `1,1` | `1,1` |

    unit_text("d1", 1)  -> "delivered on monday, 4 march 2026 to the site office"
    date_of("d1", 1)    -> "2026-03-04"
    claimed_of("d1", 1) -> "monday"
    actual_of("d1", 1)  -> "wednesday"
    date_of("d2", 1)    -> "2026-04-31"
    actual_of("d2", 1)  -> "invalid"

`is_sound("never-seen")` returns `False`, `verdict_of("never-seen")` returns `""` and
`claims_of` returns `""`, so a consumer that asks about a case the contract does not hold gets a
refusal, not a pass.

## The two documents

`d1`, a delivery date with a weekday:

    Delivered on Monday, 4 March 2026 to the site office.

4 March 2026 was a Wednesday. The model located the sentence; the weekday was computed in
contract code, not read from the model. `WRONG_DAY`, `wrong_of` names `s1`, and the claim is
stored as `s1=2026-03-04|monday|wednesday` so the disagreement is legible without reading any
prose.

`d2`, a date that does not exist:

    The parties signed on 31 April 2026 in Berlin.

April has thirty days. The contract stores `s1=2026-04-31||invalid`: the date it read, no
claimed weekday, and the fact that the date is not real. `NO_SUCH_DATE`.

## The calendar the contract uses

The weekday is computed by integer arithmetic, so it can be re-derived by hand:

    _weekday(year, month, day):
        y = year - 1 if month < 3 else year
        return (y + y//4 - y//100 + y//400 + OFFSET[month-1] + day) % 7

    OFFSET = (0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4)

Checked against dates anyone can verify independently:

    4 March 2026     ->  wednesday   (used by d1)
    9 March 2026     ->  monday
    29 February 2024 ->  thursday    (a leap day)
    25 December 2025 ->  thursday

Month lengths come from a fixed table with the leap-year rule (400, 100, 4), so 29 February 2024
is real and 29 February 2026 is not.

## Source integrity

The code in transaction 1 was decoded from the deploy payload: 22724 bytes with `\r\n` line
endings, equal to `contracts/date_claim.py` on `main` (22090 bytes) after normalising line
endings and dropping the final newline that Studio removes. It contains `def is_sound`, so the
fail-closed consumer surface is what is actually running.

Gates before that deploy: 37 direct-mode tests passed, `genvm-lint check` clean, 16 methods
(15 view, 1 write), `genvm-lint typecheck` clean, ASCII only, 0 non-ASCII bytes in contract and
tests.
