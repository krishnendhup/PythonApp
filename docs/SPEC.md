# Specification: Hello World App

| | |
|---|---|
| **Status** | Implemented |
| **Source** | `hello_world.py` |
| **Related** | [ARCHITECTURE.md](ARCHITECTURE.md) |

## 1. Purpose

A minimal command-line program that prints a greeting. It exists to prove out a
complete delivery workflow on a small codebase: linting, testing, packaging into
standalone executables, and running all of it in CI on Linux, Windows and macOS.

## 2. Scope

### In scope
- A Python program that prints a fixed greeting to standard output.
- Automated linting and unit tests.
- Standalone executables for Linux, Windows and macOS that run without Python installed.
- A CI pipeline that checks every change and produces those executables.

### Out of scope
- Command-line arguments, configuration files or environment variables.
- Reading input of any kind.
- Localization or custom greetings.
- Publishing releases or deploying anywhere. Executables are CI artifacts only.
- Code signing or notarization of the executables.

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | When run, the program writes exactly `Hello, World!` followed by a single newline (`\n`) to standard output. |
| FR-2 | The program writes nothing to standard error. |
| FR-3 | The program exits with status code `0`. |
| FR-4 | The program ignores any command-line arguments and reads no input. |
| FR-5 | The greeting logic is in an importable `main()` function in `hello_world.py`. Importing the module prints nothing. Output happens only when `main()` is called or the file is run as a script. |
| FR-6 | Each packaged executable behaves the same as FR-1 to FR-4. |

## 4. Non-functional requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Compatibility | The source runs on CPython 3.11, 3.12 and 3.13. |
| NFR-2 | Dependencies | No runtime dependencies beyond the Python standard library. |
| NFR-3 | Portability | Standalone executables are produced for Linux (x86-64), Windows (x86-64) and macOS (Apple Silicon), as listed in §5. |
| NFR-4 | Self-contained | Each executable is a single file with the Python interpreter bundled in (PyInstaller `--onefile`). |
| NFR-5 | Code quality | Source and tests pass `ruff check` and `ruff format --check` with the rules in `pyproject.toml` (`E`, `F`, `W`, `I`, `B`, `UP`). |
| NFR-6 | Reproducible tooling | Dev tool versions are pinned in `requirements-dev.txt`. |
| NFR-7 | Quality gate | No executable is built unless lint and all tests pass. |

## 5. Deliverables

Every CI run produces these artifacts. They are downloadable from the run's page in GitHub Actions.

| Platform | Runner | Artifact name | File |
|---|---|---|---|
| Linux | `ubuntu-latest` | `hello_world-linux` | `hello_world` (ELF executable) |
| Windows | `windows-latest` | `hello_world-windows` | `hello_world.exe` |
| macOS | `macos-latest` | `hello_world-macos-dmg` | `hello_world.dmg`, a disk image containing the `hello_world` executable |

## 6. Acceptance criteria

A change is acceptable when the CI workflow passes on it, which shows that:

1. **Lint:** `ruff check` and `ruff format --check` report no issues.
2. **Unit tests:** `pytest` passes on Python 3.11, 3.12 and 3.13, including:
   - `test_main_prints_greeting`: calling `main()` prints exactly `Hello, World!\n` (FR-1, FR-5).
   - `test_script_runs_as_program`: running `hello_world.py` with the interpreter prints exactly `Hello, World!\n` and exits 0 (FR-1, FR-3).
3. **Executable tests:** on each OS, the built executable runs and its output contains `Hello, World!` (FR-6).
4. **Artifacts:** all three artifacts in §5 are uploaded. The upload fails if a file is missing.

## 7. Running locally

```bash
python hello_world.py                    # run the program
pip install -r requirements-dev.txt      # install dev tools
ruff check . && ruff format --check .    # lint
pytest                                   # tests
pyinstaller --onefile --name hello_world hello_world.py   # build an executable for your OS
```

## 8. Open questions and future work

- **FR-2 has no automated test.** The tests check only standard output and the exit code.
- **The executable test is looser than FR-1.** It checks that the output *contains* the greeting, not that it matches exactly.
- **The README is still the unfilled template.** It refers to files that don't exist (`main.py`, `requirements.txt`, `LICENSE.md`).
- **Releases.** The executables could be published as GitHub Releases when a version tag is pushed.
- **Security scanning.** A dependency or code scanner was tried (Snyk) and dropped. A tokenless option such as `pip-audit` or CodeQL could be reconsidered.
