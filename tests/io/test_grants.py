"""Grants, on a real folder."""

import pytest

from asdlc.io import grants


def test_a_grant_is_held_by_its_session_until_it_is_removed(tmp_path):
    folder = tmp_path / "grants"

    assert grants.write(folder, "s-1_a")
    assert grants.held(folder, "s-1_a")
    assert not grants.held(folder, "s-2")

    grants.remove(folder, "s-1_a")
    assert not grants.held(folder, "s-1_a")
    grants.remove(folder, "s-1_a")  # removing what is not there is fine


@pytest.mark.parametrize("session", ["", "..", "../x", "a/b", "a.b"])
def test_an_id_that_could_leave_the_folder_writes_nothing(tmp_path, session):
    folder = tmp_path / "grants"

    assert not grants.write(folder, session)
    assert not grants.held(folder, session)
    grants.remove(folder, session)
    assert list(tmp_path.iterdir()) == []
