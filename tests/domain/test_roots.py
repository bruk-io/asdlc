"""Whether a root is read, decided on plain data."""

import pytest

from asdlc.domain.roots import Refusal, Root, refusal


def root(
    folder: bool = True,
    given: bool = False,
    in_git_folder: bool = False,
    below: str | None = ".",
) -> Root:
    return Root(folder, given, in_git_folder, below)


@pytest.mark.parametrize("given", [True, False])
def test_a_root_that_is_not_a_folder_is_refused(given):
    facts = root(folder=False, given=given, below=None)
    assert refusal(facts) is Refusal.NO_FOLDER


def test_a_bare_root_inside_gits_own_folder_is_refused():
    facts = root(in_git_folder=True, below=None)
    assert refusal(facts) is Refusal.IN_GIT_FOLDER


def test_a_bare_root_below_the_top_is_refused():
    assert refusal(root(below="examples/claims")) is Refusal.BELOW_TOP


@pytest.mark.parametrize(
    "facts",
    [
        root(),
        root(below=None),
        root(given=True),
        root(given=True, below="examples/claims"),
        root(given=True, in_git_folder=True, below=None),
    ],
    ids=[
        "the top",
        "in no repository",
        "the top, named",
        "below the top, named",
        "in git's folder, named",
    ],
)
def test_every_other_root_is_read(facts):
    assert refusal(facts) is None
