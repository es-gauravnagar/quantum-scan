<!-- quantum-scan: ignore-file -->
# quantum-scan

**quantum-scan** is a free GitHub Action that checks your code for cryptography that quantum computers will be able to break. For each problem it finds, it tells you the **file name, the line number, and what to use instead.**

```
src/auth.py:12: [HIGH] QS001 'RSA' - RSA is broken by Shor's algorithm. Use ML-KEM for key exchange or ML-DSA for signatures.
src/auth.py:40: [MEDIUM] QS009 'md5' - MD5 is broken classically. Use SHA-256 or SHA-3.
```

When it runs on GitHub, each problem also appears as a note on the exact line in your pull request.

---

## Table of contents

1. [Why this matters](#why-this-matters)
2. [Quick start (no coding needed)](#quick-start-no-coding-needed)
3. [Reading the results](#reading-the-results)
4. [Fixing a finding](#fixing-a-finding)
5. [Ignoring false alarms](#ignoring-false-alarms)
6. [Turning off the build failure](#turning-off-the-build-failure)
7. [Run it on your computer](#run-it-on-your-computer)
8. [What it looks for](#what-it-looks-for)
9. [Frequently asked questions](#frequently-asked-questions)

---

## Why this matters

Today's encryption, such as RSA and elliptic curves (ECDSA, ECDH), protects everything from website logins to bank transfers. A large enough quantum computer could break these. Experts recommend moving to new "post-quantum" algorithms now, because attackers can record encrypted data today and decrypt it later.

This tool finds the places in your code that still use the old algorithms, so you know what to update.

---

## Quick start (no coding needed)

You only need a GitHub account and a repository (a project folder on GitHub) that you can edit.

### Step 1: Open your repository on GitHub

Go to **github.com**, then click your repository's name.

### Step 2: Create the workflow file

A "workflow" is a small instruction file that tells GitHub what to run.

1. Click **Add file** → **Create new file**.
2. In the file name box, type exactly this (including the dots and slashes):
   ```
   .github/workflows/quantum-scan.yml
   ```
   GitHub creates the folders automatically when you type the `/`.
3. Paste this into the big text area:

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
   ```

4. Scroll down, make sure **Commit directly to the main branch** is selected, and click **Commit changes**.

> **Important:** the indentation matters. Use spaces, not tabs, and keep the lines exactly as shown.

### Step 3: Watch it run

1. Click the **Actions** tab at the top of your repository.
2. You should see a run called **quantum-scan** in progress or finished.
3. Click it, then click the **scan** job to see the full log.

The scan runs automatically on every push and every pull request from now on. You don't need to run anything else.

### Step 4 (optional): Check the results on the Actions page

Open the finished run. Any findings are listed in the log with the file and line number. The job shows a red ✗ if it found problems and a green ✓ if it found none.

---

## Reading the results

Each finding looks like this:

```
src/auth.py:12: [HIGH] QS001 'RSA' - RSA is broken by Shor's algorithm. Use ML-KEM ...
```

| Part | Meaning |
|---|---|
| `src/auth.py` | The file that contains the problem |
| `:12` | The line number |
| `[HIGH]` | How serious it is: **HIGH**, **MEDIUM**, or **LOW** |
| `QS001` | The rule ID. Look it up in [What it looks for](#what-it-looks-for) |
| `'RSA'` | The exact text that matched |
| The rest | What to use instead |

On pull requests, the same findings also appear as notes next to the changed lines, so you can see them while reviewing code.

---

## Fixing a finding

1. Open the file and go to the line number shown.
2. Replace the old algorithm with the suggestion in the message. Common replacements:

   | Old | Use instead |
   |---|---|
   | RSA, ECDH, Diffie-Hellman (key exchange) | **ML-KEM** (also called Kyber) |
   | RSA, ECDSA, DSA (signatures) | **ML-DSA** (also called Dilithium) or **SLH-DSA** |
   | MD5, SHA-1 | **SHA-256** or **SHA-3** |
   | DES, 3DES, RC4 | **AES-256-GCM** |
   | AES-128 | **AES-256** |
   | ECB mode | **GCM** or **ChaCha20-Poly1305** |

3. Commit your change. The scan runs again and the finding should disappear.

> **Tip:** Libraries change over time. Search your language's crypto library for "ML-KEM" or "post-quantum" to find current support. Replacing an algorithm is usually a library-level change, not a single-line edit.

---

## Ignoring false alarms

The scanner matches text patterns, so it sometimes reports things that aren't real cryptography. For example, the word "RSA" in a comment, or a product name. You can silence these:

- **One line:** add the comment `quantum-scan: ignore` to the end of that line.

  ```python
  old_name = "RSA"  # quantum-scan: ignore
  ```

- **Whole file:** put `quantum-scan: ignore-file` in the first 5 lines of the file, usually as a comment.

  ```python
  # quantum-scan: ignore-file
  ```

Only ignore a finding after you've checked it isn't real cryptography.

---

## Turning off the build failure

By default, the job fails (red ✗) when it finds anything. This blocks merges only if you have branch protection set up. To keep the scan as a report without failing the build, change the action step to:

```yaml
      - uses: es-gauravnagar/quantum-scan@v1
        with:
          fail-on-findings: "false"
```

---

## Run it on your computer

You don't need GitHub to use the scanner. You need Python 3.8 or newer and a copy of this repository.

```sh
# 1. Download the code
git clone https://github.com/es-gauravnagar/quantum-scan
cd quantum-scan

# 2. Scan a folder on your computer (replace the path)
python3 quantum_scan.py /path/to/your/project

# Other options
python3 quantum_scan.py . --json       # output as JSON
python3 quantum_scan.py . --github     # GitHub annotation format
python3 -m unittest discover tests     # run the tests
```

The scanner exits with code `1` if it finds anything and `0` if it finds nothing, which makes it easy to use in other scripts.

---

## What it looks for

| ID | Severity | What it matches | Why it's a problem |
|---|---|---|---|
| QS001 | HIGH | `RSA` | Broken by quantum computers (Shor's algorithm) |
| QS002 | HIGH | `DSA` | Broken by quantum computers |
| QS003 | HIGH | `ECDSA` | Broken by quantum computers |
| QS004 | HIGH | `ECDH`, `ECDHE` | Broken by quantum computers |
| QS005 | HIGH | `Ed25519`, `X25519`, `secp256r1`, `P-256`, and similar curves | Broken by quantum computers |
| QS006 | HIGH | `Diffie-Hellman`, `dh_generate` | Broken by quantum computers |
| QS007 | MEDIUM | `DES`, `3DES`, `TripleDES` | Broken, and weakened further by quantum computers |
| QS008 | MEDIUM | `RC4` | Broken even on today's computers |
| QS009 | MEDIUM | `MD5` | Broken even on today's computers |
| QS010 | MEDIUM | `SHA-1` | Broken even on today's computers |
| QS011 | LOW | `AES-128` | Quantum computers halve its strength; AES-256 is safer |
| QS012 | LOW | `ECB` mode | Reveals patterns in data |

**Quantum-safe replacements:**
- **ML-KEM** (FIPS 203, formerly Kyber): key exchange
- **ML-DSA** (FIPS 204, formerly Dilithium) and **SLH-DSA** (FIPS 205, formerly SPHINCS+): digital signatures
- **AES-256**, **SHA-256**, and **SHA-3**: symmetric encryption and hashing

---

## Frequently asked questions

**Does it cost anything?**
No. The action is free. Public repositories get free GitHub Actions minutes, and private repositories get a monthly free allowance.

**Does it send my code anywhere?**
No. It runs inside GitHub's build machine for your repository and only reads your files. Nothing is sent to an outside service.

**Does it find every problem?**
No. It is a simple pattern scanner. It catches obvious mentions of old algorithms but can miss crypto hidden behind unclear names, and it can report false alarms. Treat it as a helpful first check, not a full security audit.

**Does it work with any programming language?**
Yes, for the patterns it knows. It scans all text files, including Python, JavaScript, Java, Go, C, configuration files, and documentation.

**Which folders does it skip?**
Common dependency and build folders: `node_modules`, `venv`, `.venv`, `vendor`, `dist`, `build`, `.git`, and a few others. Files over 1 MB and binary files (such as images) are also skipped.

**Can I scan only part of my repo?**
Yes. Change the `path` setting in the action, for example:

```yaml
      - uses: es-gauravnagar/quantum-scan@v1
        with:
          path: "src"
```

**Something went wrong. What do I check?**
1. Make sure the file is at exactly `.github/workflows/quantum-scan.yml`.
2. Check the indentation in the file (spaces, not tabs).
3. Open the **Actions** tab and click the failed run to read the error message.

---

## License

MIT. See [LICENSE](LICENSE).
