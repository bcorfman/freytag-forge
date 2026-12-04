"""Pure character-name helpers shared by world and story source readers."""

from __future__ import annotations

import re
from collections.abc import Sequence


def everyday_name(record_name: str, aliases: Sequence[str] = ()) -> str:
    """Return the everyday character name selected by the alias rule."""

    alias = aliases[0] if aliases else ""
    if alias and alias[0].isupper() and re.search(rf"\b{re.escape(alias)}\b", record_name):
        return alias
    return record_name
