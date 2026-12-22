# quantum-scan: ignore-file
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import quantum_scan  # noqa: E402


def write(dirpath, name, body):
    path = os.path.join(dirpath, name)
    with open(path, "w") as fh:
        fh.write(body)
    return path


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_reports_line_numbers_and_rules(self):
        write(self.dir, "app.py", "import os\n"
                                  "key = RSA.generate(2048)\n"
                                  "h = hashlib.md5(data)\n"
                                  "ok = AES256_GCM\n")
        findings = quantum_scan.scan([self.dir])
        got = {(os.path.basename(f["file"]), f["line"], f["rule"]) for f in findings}
        self.assertIn(("app.py", 2, "QS001"), got)
        self.assertIn(("app.py", 3, "QS009"), got)
        self.assertEqual(len(findings), 2)

    def test_clean_code_has_no_findings(self):
        write(self.dir, "clean.py", "from kyber import ML_KEM_768\nkey = AES256\n")
        self.assertEqual(quantum_scan.scan([self.dir]), [])

    def test_line_ignore_comment(self):
        write(self.dir, "a.py", "x = RSA  # quantum-scan: ignore\n")
        self.assertEqual(quantum_scan.scan([self.dir]), [])

    def test_file_ignore_directive(self):
        write(self.dir, "a.py", "# quantum-scan: ignore-file\nx = RSA\n")
        self.assertEqual(quantum_scan.scan([self.dir]), [])

    def test_skips_binary_and_excluded_dirs(self):
        with open(os.path.join(self.dir, "bin.dat"), "wb") as fh:
            fh.write(b"\x00RSA\x00")
        os.makedirs(os.path.join(self.dir, "node_modules"))
        write(os.path.join(self.dir, "node_modules"), "x.js", "RSA\n")
        self.assertEqual(quantum_scan.scan([self.dir]), [])

    def test_cli_exit_codes(self):
        write(self.dir, "bad.go", "var k = ECDSA\n")
        cmd = [sys.executable, os.path.join(ROOT, "quantum_scan.py"), self.dir, "--github"]
        out = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertIn("::error file=", out.stdout)
        self.assertIn("line=1", out.stdout)

        write(self.dir, "bad.go", "var k = ML_DSA\n")
        out = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)


if __name__ == "__main__":
    unittest.main()
