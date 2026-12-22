#!/usr/bin/env python3
# quantum-scan: ignore-file
"""quantum-scan: find cryptography that is not quantum-safe.

Stdlib only. Walks the given paths, reports file:line for every match.

    python quantum_scan.py [PATH ...]            # human output
    python quantum_scan.py . --github            # GitHub annotations
    python quantum_scan.py . --json              # JSON output

Exit code is 1 if anything was found, 0 otherwise.
Suppress a line with a comment containing `quantum-scan: ignore`.
Suppress a whole file with `quantum-scan: ignore-file` in its first 5 lines.
"""
import argparse
import json
import os
import re
import sys

# (id, severity, regex, advice)
RULES = [
    ("QS001", "high", r"\bRSA\b",
     "RSA is broken by Shor's algorithm. Use ML-KEM for key exchange or ML-DSA for signatures."),
    ("QS002", "high", r"\bDSA\b",
     "DSA is broken by Shor's algorithm. Use ML-DSA or SLH-DSA."),
    ("QS003", "high", r"\bECDSA\b",
     "ECDSA is broken by Shor's algorithm. Use ML-DSA or SLH-DSA."),
    ("QS004", "high", r"\bECDHE?\b",
     "ECDH is broken by Shor's algorithm. Use ML-KEM (hybrid with X25519 is common during migration)."),
    ("QS005", "high",
     r"\b(?:Ed25519|Ed448|X25519|X448|Curve25519|Curve448|secp256k1|secp256r1|secp384r1|secp521r1"
     r"|prime256v1|P-256|P-384|P-521)\b",
     "Elliptic-curve key is broken by Shor's algorithm. Move to a post-quantum or hybrid scheme."),
    ("QS006", "high", r"\bDiffie[-_ ]?Hellman\b|\bdh_(?:generate|key)\w*",
     "Diffie-Hellman is broken by Shor's algorithm. Use ML-KEM."),
    ("QS007", "medium", r"\b(?:3DES|TripleDES|Triple-DES|DESede)\b|\bDES\b",
     "DES/3DES is broken classically and weakened by Grover's algorithm. Use AES-256."),
    ("QS008", "medium", r"\bRC4\b|\barcfour\b",
     "RC4 is broken classically. Use AES-256-GCM or ChaCha20-Poly1305."),
    ("QS009", "medium", r"(?i)\bmd5\b",
     "MD5 is broken classically. Use SHA-256 or SHA-3."),
    ("QS010", "medium", r"(?i)\bsha-?1\b",
     "SHA-1 is broken classically. Use SHA-256 or SHA-3."),
    ("QS011", "low", r"\bAES[-_ ]?128\b",
     "AES-128 is halved to ~64-bit security by Grover's algorithm. Prefer AES-256."),
    ("QS012", "low", r"\bECB\b",
     "ECB mode leaks patterns. Use GCM or ChaCha20-Poly1305."),
]

COMPILED = [(rid, sev, re.compile(pat), msg) for rid, sev, pat, msg in RULES]

SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "venv", ".venv", "__pycache__",
             "dist", "build", "vendor", ".tox", ".mypy_cache", ".pytest_cache"}
MAX_BYTES = 1024 * 1024
IGNORE_LINE = "quantum-scan: ignore"
IGNORE_FILE = "quantum-scan: ignore-file"


def is_text(data):
    return b"\x00" not in data[:8192]


def scan_file(path):
    """Yield (line_no, rule_id, severity, matched_text, advice) for one file."""
    try:
        if os.path.getsize(path) > MAX_BYTES:
            return
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return
    if not is_text(data):
        return
    text = data.decode("utf-8", errors="replace")
    lines = text.splitlines()
    if any(IGNORE_FILE in line for line in lines[:5]):
        return
    for no, line in enumerate(lines, start=1):
        if IGNORE_LINE in line:
            continue
        for rid, sev, rx, msg in COMPILED:
            m = rx.search(line)
            if m:
                yield no, rid, sev, m.group(0), msg


def walk(paths):
    for root in paths:
        if os.path.isfile(root):
            yield root
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for name in sorted(filenames):
                yield os.path.join(dirpath, name)


def scan(paths):
    findings = []
    for path in walk(paths):
        rel = os.path.relpath(path)
        for no, rid, sev, matched, msg in scan_file(path):
            findings.append({"file": rel, "line": no, "rule": rid,
                             "severity": sev, "match": matched, "message": msg})
    return findings


def gh_escape(s):
    return s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def report(findings, mode):
    if mode == "json":
        print(json.dumps(findings, indent=2))
        return
    level = {"high": "error", "medium": "warning", "low": "notice"}
    for f in findings:
        if mode == "github":
            print(f"::{level[f['severity']]} file={f['file']},line={f['line']},"
                  f"title={f['rule']}::{gh_escape(f['match'] + ' - ' + f['message'])}")
        else:
            print(f"{f['file']}:{f['line']}: [{f['severity'].upper()}] {f['rule']} "
                  f"'{f['match']}' - {f['message']}")
    if mode != "github" and findings:
        print(f"\n{len(findings)} quantum-unsafe finding(s).")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Find non-quantum-safe cryptography.")
    ap.add_argument("paths", nargs="*", default=["."], help="files or directories to scan")
    fmt = ap.add_mutually_exclusive_group()
    fmt.add_argument("--github", action="store_true", help="emit GitHub Actions annotations")
    fmt.add_argument("--json", action="store_true", help="emit JSON")
    args = ap.parse_args(argv)

    findings = scan(args.paths)
    mode = "github" if args.github else "json" if args.json else "text"
    report(findings, mode)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
