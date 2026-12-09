"""SID canonical JSON, for hashing a genome.

This is a stdlib-only copy of the rule set in the ``sid`` repository
(``implementations/python/canonical.py``, documented in ``spec/genome.md``). It
exists so this package can hash a genome exactly as SID does without importing
``sid``. The shared vectors in ``tests/vectors/genome-vectors.json`` (copied from
``sid`` at the commit named in ``tests/vectors/README.md``) prove the two agree.

Rules:
- object keys sorted, compact separators ``,`` and ``:``;
- every non-ASCII character AND DEL (U+007F) written as a ``\\uXXXX`` escape
  (Python's default ``ensure_ascii`` does this; JavaScript's ``JSON.stringify``
  does not escape DEL, which is why SID's TypeScript side adds that escape);
- empty arrays and empty objects removed, bottom-up;
- floats with an integral value written as integers (``178.0`` -> ``178``).
"""

from __future__ import annotations

import json
from typing import Any


def _canon_numbers(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _canon_numbers(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_canon_numbers(v) for v in value]
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def _prune(value: Any) -> Any:
    if isinstance(value, (list, tuple)):
        return [_prune(v) for v in value]
    if isinstance(value, dict):
        out = {}
        for key in sorted(value):
            pruned = _prune(value[key])
            if pruned == [] or pruned == {}:
                continue
            out[key] = pruned
        return out
    return value


def canonical_json(document: Any) -> str:
    """SID canonical JSON of any JSON-compatible value (no key is dropped)."""
    return json.dumps(_prune(_canon_numbers(document)), sort_keys=True, separators=(",", ":"))
