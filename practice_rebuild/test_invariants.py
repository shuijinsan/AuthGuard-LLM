import unittest

from invariant_loader import (
    load_invariants,
    format_invariants
)


class InvariantTests(unittest.TestCase):

    def test_three_invariants_exist(self):
        data = load_invariants()

        self.assertEqual(len(data), 3)

        self.assertEqual(
            set(data.keys()),
            {"INV-01", "INV-02", "INV-03"}
        )

    def test_invariant_fields(self):
        data = load_invariants()

        for item in data.values():
            self.assertIn("name", item)
            self.assertIn("description", item)

            self.assertTrue(item["name"])
            self.assertTrue(item["description"])

    def test_format_output(self):
        data = load_invariants()
        text = format_invariants(data)

        self.assertIn("INV-01", text)
        self.assertIn("INV-02", text)
        self.assertIn("INV-03", text)


if __name__ == "__main__":
    unittest.main()
