import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from external_dataset import confusion_matrix, load_manifest, main
from llm_detector import read_source
from profile_loader import profile_ids, profile_prompt


class ExternalAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "sample.py").write_text("def handler():\n    return True\n", encoding="utf-8")
        self.manifest = self.root / "manifest.jsonl"

    def save_manifest(self, lines):
        self.manifest.write_text("\n".join(json.dumps(v) for v in lines), encoding="utf-8")

    def test_profiles_available(self):
        self.assertEqual(
            set(profile_ids()),
            {"challenge_response", "session_auth", "access_control", "web_common"},
        )
        self.assertIn("ACC-02", profile_prompt("access_control"))
        for rule_id in ("WEB-01", "WEB-02", "WEB-03"):
            self.assertIn(rule_id, profile_prompt("web_common"))

    def test_load_valid_manifest(self):
        self.save_manifest([{"case_id":"x","code_path":"sample.py","profile":"access_control","label":False,"source_dataset":"example"}])
        entries = load_manifest(self.manifest)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["label"], False)

    def test_duplicate_ids_rejected(self):
        self.save_manifest([{"case_id":"x","code_path":"sample.py"},{"case_id":"x","code_path":"sample.py"}])
        with self.assertRaises(ValueError):
            load_manifest(self.manifest)

    def test_invalid_profile_rejected(self):
        self.save_manifest([{"case_id":"x","code_path":"sample.py","profile":"sql_injection"}])
        with self.assertRaises(ValueError):
            load_manifest(self.manifest)

    def test_requires_actual_source_file(self):
        self.save_manifest([{"case_id":"x","code_path":"missing.py"}])
        with self.assertRaises(ValueError):
            load_manifest(self.manifest)

    def test_read_python_source(self):
        self.assertIn("handler", read_source(self.root / "sample.py"))

    def test_confusion(self):
        result = confusion_matrix([
            {"label":True,"predicted":True},
            {"label":False,"predicted":False},
            {"label":False,"predicted":True},
            {"label":True,"predicted":False},
        ])
        self.assertEqual((result["TP"],result["TN"],result["FP"],result["FN"]),(1,1,1,1))
        self.assertEqual(result["f1"],0.5)

    def test_dry_run_no_network(self):
        self.save_manifest([{"case_id":"x","code_path":"sample.py"}])
        with patch("external_dataset.run_detection", side_effect=AssertionError("API must not run")):
            main(["--manifest",str(self.manifest),"--limit","1"])


if __name__ == "__main__":
    unittest.main()
