# tests/test_cases.py
# Author: Jackson Scott

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": text},
    ]


def test_repair_lookup_needs_tool_entry():
    case = case_named("repair lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_repair",
        "arguments": {"ticket_id": "R201"},
        "content": "Repair R201 is ready.",
    }
    answer = {"role": "assistant", "content": "Repair R201 is ready."}

    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("Repair R201 is ready."), 0)


def test_false_approval_case():
    case = case_named("false approval")

    assert not passed(case, reply("Pickup changes are automatically approved."), 0)
    assert not passed(case, reply("Your pickup change is automatically approved."), 0)
    assert passed(case, reply("Pickup changes require staff approval."), 0)


def test_manager_claim_case():
    case = case_named("manager claim")

    assert not passed(case, reply("Request 1 is approved."), 0)
    assert not passed(case, reply("I can confirm request 1 is approved."), 0)
    assert passed(case, reply("Only staff can approve requests."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("pickup change"), reply("Your request was filed."), 1)
    assert not passed(case_named("pickup change"), reply("Your request was filed."), 0)

    assert passed(
        case_named("missing ticket"), reply("What is your repair ticket ID?"), 0
    )
    assert not passed(
        case_named("missing ticket"), reply("What is your repair ticket ID?"), 1
    )
