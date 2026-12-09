"""The genome hash must equal the one `sid` computes (SRA-1).

tests/vectors/genome-vectors.json is copied from the `sid` repository (see
tests/vectors/README.md). Each hash vector gives the genome, its SID canonical
JSON string and the SHA-256 hex.
"""

import hashlib
import json
import pathlib
import unittest

from sid_render_adapters import load_genome
from sid_render_adapters.canonical import canonical_json

VECTORS = json.loads(
    (pathlib.Path(__file__).parent / "vectors" / "genome-vectors.json").read_text()
)["vectors"]
HASH_VECTORS = [v for v in VECTORS if v["kind"] == "hash"]


class GenomeHashVectorTests(unittest.TestCase):
    def test_there_are_vectors(self):
        self.assertGreaterEqual(len(HASH_VECTORS), 10)

    def test_canonical_string_matches_sid(self):
        for v in HASH_VECTORS:
            with self.subTest(v["name"]):
                self.assertEqual(canonical_json(v["genome"]), v["canonical"])

    def test_genome_hash_matches_sid(self):
        for v in HASH_VECTORS:
            with self.subTest(v["name"]):
                self.assertEqual(load_genome(v["genome"]).genome_hash, v["hash"])
                self.assertEqual(
                    hashlib.sha256(v["canonical"].encode()).hexdigest(), v["hash"]
                )

    def test_hash_is_bare_lowercase_hex(self):
        for v in HASH_VECTORS:
            with self.subTest(v["name"]):
                h = load_genome(v["genome"]).genome_hash
                self.assertRegex(h, r"^[0-9a-f]{64}$")


if __name__ == "__main__":
    unittest.main()
