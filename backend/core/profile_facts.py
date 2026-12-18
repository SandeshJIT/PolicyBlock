"""The facts rules can use, worked out from a profile's raw data.

Every fact is called as fact(profile, as_of, ...). The date is always passed in,
never today's date, so results can be repeated. When the raw data a fact needs
wasn't recorded, it returns Truth.UNKNOWN instead of guessing.

Importing this file registers the facts (see core/facts.py).
"""

from datetime import date

from core.facts import fact
from core.logic import Truth
from core.profile import PetitionResult, Profile, Status

DAYS_PER_YEAR = 365


@fact(
    "status_held_on",
    "The person's immigration status on the date, or None if they held none.",
    requires=["status_history"],
)
def status_held_on(profile: Profile, as_of: date) -> Status | None:
    # Latest start first, so on a change-of-status day the new status wins.
    for interval in sorted(profile.status_history, key=lambda s: s.start, reverse=True):
        if interval.start <= as_of and (interval.end is None or as_of <= interval.end):
            return interval.status
    return None


def _stays_in_us_up_to(profile: Profile, as_of: date) -> list[tuple[date, date | None]] | None:
    """Each stay in the US up to as_of, as (entered, left). left is None if still there.

    Entries and exits are merged into one timeline so each entry pairs with the next exit.
    On a same-day entry and exit, "entry" sorts before "exit", so the entry comes first.

    None if entries or exits weren't recorded.
    """
    if profile.entries is None or profile.exits is None:
        return None
    events = sorted(
        [(e.entered_on, "entry") for e in profile.entries]
        + [(x.exited_on, "exit") for x in profile.exits]
    )
    stays = []
    entered = None
    for day, kind in events:
        if day > as_of:
            break
        if kind == "entry":
            entered = day
        elif entered is not None:
            stays.append((entered, day))
            entered = None
    if entered is not None:
        stays.append((entered, None))
    return stays


@fact(
    "years_in_us_since_last_entry",
    "Years in the US since the person's last entry, without leaving; 0 if outside the US on the date. "
    "Use when the policy says continuous, without leaving, or since the most recent arrival. "
    'Only if the policy says neither (just "in the US for N years"), mark the condition ambiguous '
    "with both year facts as candidates; otherwise it is not ambiguous.",
    requires=["entries", "exits"],
)
def years_in_us_since_last_entry(profile: Profile, as_of: date) -> float | Truth:
    stays = _stays_in_us_up_to(profile, as_of)
    if stays is None:
        return Truth.UNKNOWN
    if not stays or stays[-1][1] is not None:
        return 0.0
    entered = stays[-1][0]
    return (as_of - entered).days / DAYS_PER_YEAR


@fact(
    "total_years_in_us_across_all_stays",
    "Total years the person has spent in the US across all stays, up to the date. "
    "Use when the policy says all stays, in total, or counting every stay together. "
    'Only if the policy says neither (just "in the US for N years"), mark the condition ambiguous '
    "with both year facts as candidates; otherwise it is not ambiguous.",
    requires=["entries", "exits"],
)
def total_years_in_us_across_all_stays(profile: Profile, as_of: date) -> float | Truth:
    stays = _stays_in_us_up_to(profile, as_of)
    if stays is None:
        return Truth.UNKNOWN
    days = sum(((left or as_of) - entered).days for entered, left in stays)
    return days / DAYS_PER_YEAR


@fact(
    "has_petition_with_form_and_result",
    "Returns true or false: whether the person has a petition of this form, "
    "with one of these results, filed on or before the date. "
    'Args: form (e.g. "I-129"), results (a list of "pending", "approved", "denied").',
    requires=["petitions"],
)
def has_petition_with_form_and_result(
    profile: Profile, as_of: date, form: str, results: list[PetitionResult]
) -> bool | Truth:
    if profile.petitions is None:
        return Truth.UNKNOWN
    for petition in profile.petitions:
        same_form = petition.form == form
        result_counts = petition.result in results
        filed_by_date = petition.filed_on <= as_of
        if same_form and result_counts and filed_by_date:
            return True
    return False
