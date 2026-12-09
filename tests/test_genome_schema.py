"""load_genome must agree with schema/genome.schema.json (SRA-2).

The schema is a copy of sid's `schema/genome.schema.json` (see
schema/README.md). The validity vectors are sid's shared vectors. `load_genome`
is hand-written (this package has no dependencies); the optional second test
checks the real schema with `jsonschema` when it is installed and is skipped
cleanly otherwise.
"""

import json
import pathlib
import unittest

from sid_render_adapters import GenomeError, load_genome

HERE = pathlib.Path(__file__).parent
VALID = [
    v
    for v in json.loads((HERE / "vectors" / "genome-vectors.json").read_text())["vectors"]
    if v["kind"] == "valid"
]
SCHEMA = json.loads((HERE.parent / "schema" / "genome.schema.json").read_text())

try:
    import jsonschema
except ImportError:  # pragma: no cover - depends on the environment
    jsonschema = None


def accepts(genome):
    try:
        load_genome(genome)
        return True
    except GenomeError:
        return False


class GenomeSchemaAgreementTests(unittest.TestCase):
    def test_there_are_vectors(self):
        self.assertGreaterEqual(len(VALID), 10)

    def test_load_genome_agrees_with_every_validity_vector(self):
        for v in VALID:
            with self.subTest(v["name"]):
                self.assertEqual(accepts(v["genome"]), v["valid"])

    @unittest.skipIf(jsonschema is None, "jsonschema not installed")
    def test_real_schema_agrees_with_every_validity_vector(self):
        validator = jsonschema.Draft202012Validator(SCHEMA)
        for v in VALID:
            with self.subTest(v["name"]):
                self.assertEqual(validator.is_valid(v["genome"]), v["valid"])


if __name__ == "__main__":
    unittest.main()
