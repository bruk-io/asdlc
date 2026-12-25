import pytest

from asdlc.domain.policies import PATH, Policy, policies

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
