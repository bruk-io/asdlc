"""The policies a repository declares: the list in `.asdlc/policies.md`.

The file holds one table, with a row for each policy:

    | Skill | Owner | Retired |
    |---|---|---|
    | pii-in-logs | Security team | |

A list that cannot be read is a finding and is never taken as empty.
"""

import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from asdlc.domain import scaffold
from asdlc.domain.documents import Finding, Kind, frontmatter

PATH = ".asdlc/policies.md"

_RULE_NAME = "policy-list"
_HEADER = ("Skill", "Owner", "Retired")
_CELL = re.compile(r"(?<!\\)\|")
_DASHES = re.compile(r":?-+:?")
_PART = r"[A-Za-z0-9][A-Za-z0-9_-]*"
_NAME = re.compile(rf"{_PART}(?::{_PART})?")


@dataclass(frozen=True)
class Policy:
    """One declared policy: the skill that holds it, and who answers for it."""

    name: str
    owner: str
    retired: bool


def _cells(line: str) -> tuple[str, ...]:
    """Split a table's line into its cells."""
    inner = line.removeprefix("|")
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return tuple(cell.strip().replace("\\|", "|") for cell in _CELL.split(inner))


def _tables(text: str) -> tuple[tuple[str, ...], ...]:
    """Give each table in a text as its lines.

    A table starts at a line that starts with '|' and runs to a blank line, a
    heading or a code fence, so a row that lost its first '|' is still a row.
    A table inside a code fence is an example, and is left out.
    """
    tables: list[list[str]] = []
    current: list[str] | None = None
    fenced = False
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            current = None
        elif fenced or not stripped or stripped.startswith("#"):
            current = None
        elif current is not None:
            current.append(stripped)
        elif stripped.startswith("|"):
            current = [stripped]
            tables.append(current)
    return tuple(tuple(table) for table in tables)


def _has_header(table: tuple[str, ...]) -> bool:
    """Say whether a table starts with the list's header and its rule of dashes."""
    if len(table) < 2 or _cells(table[0]) != _HEADER:
        return False
    rule = _cells(table[1])
    return len(rule) == len(_HEADER) and all(_DASHES.fullmatch(c) for c in rule)


def _row_problems(policy: Policy, retired: str) -> tuple[str, ...]:
    """Say what is wrong with one row, on its own."""
    name, owner = policy.name, policy.owner
    problems = []
    if not name:
        problems.append(f"a row owned by '{owner}' has no name")
    elif not _NAME.fullmatch(name):
        problems.append(
            f"'{name}' is not a skill's name: write <skill> or <plugin>:<skill> "
            "as plain text"
        )
    if not owner:
        problems.append(f"the row '{name}' has no owner")
    if retired not in ("", "yes"):
        problems.append(
            f"the row '{name}' has '{retired}' under Retired, which is empty or 'yes'"
        )
    return tuple(problems)


def policies(
    text: str | None, undecodable: bool = False
) -> tuple[tuple[Policy, ...], tuple[Finding, ...]]:
    """Read the declared policies from the list's text; None when there is no file.

    Give the policies in the file's order, and what is wrong with the list. With
    anything wrong it gives no policy, so look at the findings first.
    `undecodable` says the file is there and is not UTF-8, so there is no text.
    """
    if undecodable:
        return (), (Finding(PATH, _RULE_NAME, "the file is not UTF-8"),)
    if text is None:
        return (), ()
    tables = _tables(text)
    if len(tables) != 1 or not _has_header(tables[0]):
        message = (
            "the file must hold exactly one table, with the header "
            "'| Skill | Owner | Retired |' and a rule of dashes under it"
        )
        return (), (Finding(PATH, _RULE_NAME, message),)
    declared = []
    problems: list[str] = []
    for line in tables[0][2:]:
        name, owner, retired, *_ = (*_cells(line), "", "")
        policy = Policy(name, owner, retired == "yes")
        problems += _row_problems(policy, retired)
        declared.append(policy)
    counts = Counter(policy.name for policy in declared if policy.name)
    problems += [f"'{name}' is listed twice" for name, n in counts.items() if n > 1]
    if problems:
        return (), tuple(Finding(PATH, _RULE_NAME, problem) for problem in problems)
    return tuple(declared), ()


@dataclass(frozen=True)
class Refusal:
    """Why a spec's policies are not written."""

    reason: str
    no_spec: bool = False  # the slug matched no spec


def spec_set(
    slug: str,
    spec: str | None,
    on_main: bool,
    listed: str | None,
    names: Sequence[str],
    list_undecodable: bool = False,
    spec_undecodable: bool = False,
) -> str | Refusal:
    """Decide what `spec set` writes, or why it writes nothing.

    `spec` is the spec's text, None when there is no file, and `listed` is the
    policy list's, None when there is no list. Give the spec's new text, with
    the names in the order given and each once. `spec_undecodable` says the spec
    is there and is not UTF-8, so there is no text.
    """
    path = scaffold.path(Kind.SPEC, slug)
    if on_main:
        return Refusal(f"{path} is on main, and an accepted spec is not edited")
    if spec_undecodable:
        return Refusal(f"{path} cannot be read: the file is not UTF-8")
    if spec is None:
        return Refusal(f"'{slug}' has no spec: there is no {path}", no_spec=True)
    declared, found = policies(listed, list_undecodable)
    if found:
        wrong = "; ".join(finding.message for finding in found)
        return Refusal(f"{PATH} cannot be read: {wrong}")
    in_use = {policy.name for policy in declared if not policy.retired}
    wanted = tuple(dict.fromkeys(names))
    if unknown := [name for name in wanted if name not in in_use]:
        given = ", ".join(f"'{name}'" for name in unknown)
        return Refusal(f"not a policy in use in {PATH}: {given}")
    *_, problems = frontmatter(spec.replace("\r\n", "\n"))
    if problems:
        return Refusal(f"{path} has malformed frontmatter: {'; '.join(problems)}")
    written = scaffold.with_policies(spec, wanted)
    if written is None:
        return Refusal(
            f"{path} has malformed frontmatter: there is no 'kind:' line to put "
            "'policies' under"
        )
    return written
