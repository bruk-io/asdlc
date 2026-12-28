import pytest

from asdlc.domain.policies import PATH, Policy, Refusal, policies, spec_set

HEADER = "| Skill | Owner | Retired |\n|---|---|---|\n"
ROW = "| pii-in-logs | Security team | |\n"


def test_the_table_gives_its_policies_in_order_and_which_are_retired():
    text = (
        "# Policies\n\nWhat specs here follow.\n\n"
        + HEADER
        + ROW
        + "| claudecode-authoring:authoring-skills | Bruk Habtu | yes |\n"
    )
    assert policies(text) == (
        (
            Policy("pii-in-logs", "Security team", False),
            Policy("claudecode-authoring:authoring-skills", "Bruk Habtu", True),
        ),
        (),
    )


@pytest.mark.parametrize("text", [None, HEADER], ids=["no file", "no rows"])
def test_no_file_and_a_header_with_no_rows_declare_none(text):
    assert policies(text) == ((), ())


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("", "exactly one table"),
        ("# Policies\n", "exactly one table"),
        (HEADER + ROW + "\n" + HEADER, "exactly one table"),
        (HEADER + ROW + "\n| Other |\n|---|\n", "exactly one table"),
        ("| Skill | Owner |\n|---|---|\n| a | b |\n", "exactly one table"),
        ("| Owner | Skill | Retired |\n|---|---|---|\n", "exactly one table"),
        ("| Skill | Owner | Retired |\n" + ROW, "exactly one table"),
        ("| Skill | Owner | Retired |\n|---|---|\n", "exactly one table"),
        ("```\n" + HEADER + "```\n", "exactly one table"),
        (HEADER + "| | Security team | |\n", "has no name"),
        (HEADER + "| pii-in-logs | | |\n", "has no owner"),
        (HEADER + "| pii-in-logs |\n", "has no owner"),
        (HEADER + "| `pii-in-logs` | Security team | |\n", "not a skill's name"),
        (HEADER + "| a:b:c | Security team | |\n", "not a skill's name"),
        (HEADER + "| two words | Security team | |\n", "not a skill's name"),
        (HEADER + "| ../secrets | Security team | |\n", "not a skill's name"),
        (HEADER + "| pii-in-logs | Security team | no |\n", "empty or 'yes'"),
        (HEADER + ROW + ROW, "listed twice"),
        (HEADER + ROW + "and these are the policies\n", "not a skill's name"),
    ],
)
def test_a_list_that_cannot_be_read_is_found_and_gives_no_policy(text, said):
    declared, found = policies(text)
    assert declared == ()
    assert {(f.path, f.rule) for f in found} == {(PATH, "policy-list")}
    assert any(said in f.message for f in found)


def test_a_row_that_lost_its_first_pipe_is_still_a_row():
    declared, found = policies(HEADER + ROW + "logging | Platform team | |\n")
    assert found == ()
    assert [p.name for p in declared] == ["pii-in-logs", "logging"]


SPEC = "---\nkind: spec\n---\n# Spec\n"
LISTED = (
    HEADER
    + ROW
    + "| logging | Platform team | |\n"
    + "| old-rule | Security team | yes |\n"
)


def test_spec_set_keeps_the_names_in_the_order_given_and_each_once():
    names = ["logging", "pii-in-logs", "logging"]
    assert spec_set("claims", SPEC, False, LISTED, names) == (
        "---\nkind: spec\npolicies: [logging, pii-in-logs]\n---\n# Spec\n"
    )


@pytest.mark.parametrize("listed", [None, LISTED])
def test_spec_set_with_no_name_writes_an_empty_list(listed):
    written = spec_set("claims", SPEC, False, listed, [])
    assert written == "---\nkind: spec\npolicies: []\n---\n# Spec\n"


@pytest.mark.parametrize(
    "spec, on_main, listed, names, said",
    [
        (SPEC, True, LISTED, [], "is on main"),
        (None, True, LISTED, [], "is on main"),
        (SPEC, False, LISTED, ["nothing"], "not a policy in use"),
        (SPEC, False, LISTED, ["old-rule"], "not a policy in use"),
        (SPEC, False, None, ["pii-in-logs"], "not a policy in use"),
        (SPEC, False, HEADER + "| a | | |\n", [], "cannot be read"),
        ("# Spec\n", False, LISTED, [], "malformed frontmatter"),
        ("---\nkind: spec\n  - a\n---\n", False, LISTED, [], "malformed frontmatter"),
        ("---\n---\n", False, LISTED, [], "no 'kind:' line"),
    ],
)
def test_spec_set_refuses_and_says_why(spec, on_main, listed, names, said):
    refused = spec_set("claims", spec, on_main, listed, names)
    assert isinstance(refused, Refusal)
    assert said in refused.reason
    assert not refused.no_spec


def test_spec_set_refuses_a_slug_with_no_spec_as_matching_nothing():
    assert spec_set("claims", None, False, LISTED, []) == Refusal(
        "'claims' has no spec: there is no intent/claims/spec.md", no_spec=True
    )


def test_a_list_that_is_not_utf8_is_found_and_gives_no_policy():
    declared, found = policies(None, undecodable=True)
    assert declared == ()
    assert [(f.path, f.rule, f.message) for f in found] == [
        (PATH, "policy-list", "the file is not UTF-8")
    ]


def test_spec_set_refuses_a_list_that_is_not_utf8_with_its_path():
    spec = "---\nkind: spec\n---\n"
    refused = spec_set("claims", spec, False, None, [], list_undecodable=True)
    assert refused == Refusal(f"{PATH} cannot be read: the file is not UTF-8")


def test_spec_set_refuses_a_spec_that_is_not_utf8_with_its_path():
    refused = spec_set("claims", None, False, LISTED, [], spec_undecodable=True)
    assert refused == Refusal(
        "intent/claims/spec.md cannot be read: the file is not UTF-8", no_spec=False
    )


def test_spec_set_refuses_an_undecodable_spec_on_main_for_being_on_main():
    refused = spec_set("claims", None, True, LISTED, [], spec_undecodable=True)
    assert isinstance(refused, Refusal)
    assert "is on main" in refused.reason


@pytest.mark.parametrize(
    "example",
    [
        "~~~\n" + HEADER + ROW + "~~~\n",
        "````\n```\n" + HEADER + ROW + "```\n````\n",
        "  ~~~\n" + HEADER + ROW + "  ~~~\n",
    ],
    ids=["tildes", "a longer fence", "indented"],
)
def test_a_table_inside_any_code_fence_is_an_example(example):
    declared, found = policies(HEADER + ROW + "\n" + example)
    assert found == ()
    assert [p.name for p in declared] == ["pii-in-logs"]
