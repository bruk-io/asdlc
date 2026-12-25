"""Whether a root is read, decided on plain data."""

from asdlc.domain.roots import Refusal, Root, refusal


def test_a_root_that_is_not_a_folder_is_refused():
    assert refusal(Root(folder=False)) is Refusal.NO_FOLDER


def test_a_root_that_is_a_folder_is_read():
    assert refusal(Root(folder=True)) is None
