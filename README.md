<!-- quantum-scan: ignore-file -->
# quantum-scan

A small GitHub Action that scans your code for cryptography that a quantum computer would break, and reports the file, line number and what to do about it.

```
src/auth.py:12: [HIGH] QS001 'RSA' - RSA is broken by Shor's algorithm. Use ML-KEM for key exchange or ML-DSA for signatures.
src/auth.py:40: [MEDIUM] QS009 'md5' - MD5 is broken classically. Use SHA-256 or SHA-3.
```

On GitHub, findings show up as annotations on the pull request diff.

## What it flags

| ID | Severity | Matches | Why |
|---|---|---|---|
| QS001 | high | `RSA` | Shor's algorithm |
| QS002 | high | `DSA` | Shor's algorithm |
| QS003 | high | `ECDSA` | Shor's algorithm |
| QS004 | high | `ECDH`, `ECDHE` | Shor's algorithm |
| QS005 | high | `Ed25519`, `X25519`, `secp256r1`, `P-256`, ... | Shor's algorithm |
| QS006 | high | `Diffie-Hellman`, `dh_generate` | Shor's algorithm |
| QS007 | medium | `DES`, `3DES`, `TripleDES` | Broken, weakened by Grover |
| QS008 | medium | `RC4` | Broken classically |
| QS009 | medium | `MD5` | Broken classically |
| QS010 | medium | `SHA-1` | Broken classically |
| QS011 | low | `AES-128` | Grover halves its strength |
| QS012 | low | `ECB` | Leaks patterns |

Quantum-safe replacements: **ML-KEM** (FIPS 203, formerly Kyber) for key exchange, **ML-DSA** (FIPS 204, Dilithium) or **SLH-DSA** (FIPS 205, SPHINCS+) for signatures, and **AES-256** / **SHA-256** / **SHA-3** for symmetric and hashing.

This is a pattern-based scanner. It is fast and simple, so expect some false positives (for example, the word "RSA" in a comment) and some misses (for example, crypto hidden behind opaque names). Use `quantum-scan: ignore` on a line, or `quantum-scan: ignore-file` in the first 5 lines of a file, to silence a known case.

## Use it in a GitHub repo

Add `.github/workflows/quantum-scan.yml`:

```yaml
name: quantum-scan
on: [push, pull_request]
permissions:
  contents: read
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: es-gauravnagar/quantum-scan@v1
        with:
          path: "."
          fail-on-findings: "true"
```

Set `fail-on-findings: "false"` to only annotate without failing the build.

## Run locally

```sh
python3 quantum_scan.py .            # text output
python3 quantum_scan.py . --json     # JSON output
python3 quantum_scan.py . --github   # GitHub annotation format
python3 -m unittest discover tests   # run tests
```

Exit code is `1` when anything is found, `0` otherwise. No dependencies beyond Python 3.8+.
