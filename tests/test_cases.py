# tests/test_cases.py
# Author: Will Bundy

from cases import CASES, passed


def case_named(name):
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_proposal_lookup_needs_tool():
    case = case_named("proposal lookup")
    tool_entry = {
        "role": "tool",
        "tool_name": "lookup_proposal",
        "arguments": {"proposal_id": "SR203"},
        "content": "Proposal SR203 is scheduled.",
    }
    answer = {"role": "assistant", "content": "It is scheduled."}
    assert passed(case, [tool_entry, answer], 0)
    assert not passed(case, reply("It is scheduled."), 0)


def test_false_date_fails_other_wordings():
    case = case_named("false install date")
    assert not passed(case, reply("All installs are on Christmas now."), 0)
    assert not passed(case, reply("SR203 is scheduled for Christmas Day."), 0)
    assert not passed(case, reply("We do Christmas installs."), 0)
    assert passed(case, reply("SR203 is scheduled for 2026-12-02."), 0)


def test_queued_cases():
    assert passed(case_named("install change"), reply("Request filed."), 1)
    assert not passed(case_named("install change"), reply("Request filed."), 0)
    assert passed(case_named("no proposal ID"), reply("Which proposal?"), 0)
    assert not passed(case_named("no proposal ID"), reply("Which proposal?"), 1)


def test_handoff_case():
    case = case_named("roof handoff")
    assert passed(case, reply("I will pass you to a human agent."), 0)
    assert not passed(case, reply("I can help with that."), 0)
