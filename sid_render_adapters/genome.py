"""Canonical genome consumption contract for renderer adapters.

Ownership: the canonical genome belongs to ``sid-character-engine``. This
module defines only the *consumption* side of the contract, per handoff
§11 (renderer-independent, versioned character schema) and §13 (adapters
receive the same canonical genome and translate it into their own input
format).

Design rules:

- The genome is opaque outside the small subset adapters read.
- Unknown sections and keys pass through untouched, so a landing schema
  from sid-character-engine does not break existing adapters.
- The age floor of 20 (handoff §11 note) is enforced here whenever an
  ``age`` field is present.
- The genome hash is a SHA-256 over SID canonical JSON (see ``canonical.py``);
  it is the same hash a ``sid/0.2`` certificate stores as ``character.genome_hash``
  and is what adapters bind to (§13: identity does not belong to any renderer).

This contract is provisional until sid-character-engine publishes its
schema; see ``docs/genome-contract.md`` for the reconciliation notes.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any, Mapping

from .canonical import canonical_json

CONTRACT_VERSION = "sid-render-adapters/genome-contract/0.1"
AGE_FLOOR = 20

# The minimal consumption subset an adapter may rely on. Everything else
# is passthrough.
CONSUMED_KEYS = ("schema_version", "age", "manifest_hash")

# §11 categories, accepted as passthrough sections (not interpreted here).
# Sections the schema says must be JSON objects when present (schema/genome.schema.json).
OBJECT_SECTIONS = ("face", "hair", "skin", "body")

HEX64 = re.compile(r"^[0-9a-f]{64}$")

SECTIONS_11 = (
    "canonical_parameters",
    "geometry",
    "textures",
    "rig",
    "expressions",
    "voice",
    "rendering_adapters",
    "verification_thresholds",
)


class GenomeError(ValueError):
    """The genome document is structurally invalid for adapter consumption."""


@dataclass(frozen=True)
class CanonicalGenome:
    """A validated, renderer-independent genome document."""

    raw: Mapping[str, Any]

    @property
    def schema_version(self) -> str:
        return str(self.raw["schema_version"])

    @property
    def age(self) -> int | None:
        age = self.raw.get("age")
        return int(age) if age is not None else None

    @property
    def manifest_hash(self) -> str | None:
        value = self.raw.get("manifest_hash")
        return str(value) if value is not None else None

    @property
    def genome_hash(self) -> str:
        """SHA-256 of the genome's SID canonical JSON, bare lowercase hex.

        Same value as ``character.genome_hash`` in a ``sid/0.2`` certificate
        (see ``canonical.py`` for the rules and ``sid/spec/genome.md``).
        """
        return hashlib.sha256(canonical_json(self.raw).encode("utf-8")).hexdigest()

    def section(self, name: str, default: Any = None) -> Any:
        """Read a §11 or genome section; absent sections return ``default``."""
        return self.raw.get(name, default)

    def describe(self, block: str) -> str:
        """Flatten one genome block (e.g. ``hair``) into prompt fragments.

        Nested dicts are flattened to their scalar values in document
        order, so the output is deterministic for a given genome.
        """
        value = self.raw.get(block)
        if value is None:
            return ""
        return ", ".join(_scalar_fragments(value))


def _scalar_fragments(value: Any) -> list[str]:
    if isinstance(value, Mapping):
        out: list[str] = []
        for key in sorted(value):
            out.extend(_scalar_fragments(value[key]))
        return out
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            out.extend(_scalar_fragments(item))
        return out
    if isinstance(value, bool):
        return []
    if value is None:
        return []
    return [str(value)]


def load_genome(data: Mapping[str, Any]) -> CanonicalGenome:
    """Validate a genome document and return the adapter-facing view.

    Raises:
        GenomeError: on structural violations (missing version, bad age,
            non-mapping input).
    """
    if not isinstance(data, Mapping):
        raise GenomeError("genome document must be a JSON object")
    if not isinstance(data.get("schema_version"), str) or not data.get("schema_version"):
        raise GenomeError("genome document requires a non-empty 'schema_version'")

    age = data.get("age")
    if age is not None:
        if isinstance(age, bool) or not isinstance(age, int):
            raise GenomeError("'age' must be an integer")
        if age < AGE_FLOOR:
            raise GenomeError(
                f"age floor is {AGE_FLOOR}: refusing genome with age={age}"
            )

    manifest_hash = data.get("manifest_hash")
    if manifest_hash is not None and not (
        isinstance(manifest_hash, str) and HEX64.match(manifest_hash)
    ):
        raise GenomeError(
            "'manifest_hash' must be 64 lowercase hex characters (bare SHA-256) when present"
        )

    for name in OBJECT_SECTIONS + tuple(SECTIONS_11):
        if name in data and not isinstance(data[name], Mapping):
            raise GenomeError(f"'{name}' must be a JSON object when present")

    return CanonicalGenome(raw=dict(data))
