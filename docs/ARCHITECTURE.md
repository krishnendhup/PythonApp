# Architecture

This document describes how the Hello World app is structured, tested, built and
delivered. For what the app must do, see [SPEC.md](SPEC.md).

## 1. Overview

The system has two parts:

1. **The application:** one Python module, `hello_world.py`, with no dependencies.
2. **The delivery pipeline:** a GitHub Actions workflow that lints and tests the
   code, then uses PyInstaller to package it into a standalone executable for each OS.

There is no server, database or network access. All of the complexity is in the build and delivery path.

```mermaid
flowchart LR
    dev[Developer] -->|push / PR to main| gh[GitHub]
    gh --> ci[CI workflow]
    ci --> lint[lint]
    ci --> test[test x3 Python versions]
    lint --> build[build x3 OS]
    test --> build
    build --> art[(Artifacts:<br/>linux / windows / macos-dmg)]
```

## 2. Repository layout

```
PythonApp/
├── hello_world.py              # Application: main() + script entry point
├── tests/
│   └── test_hello_world.py     # pytest suite (in-process + subprocess tests)
├── pyproject.toml              # pytest and ruff configuration
├── requirements-dev.txt        # Pinned dev tools: pytest, ruff
├── .github/workflows/build.yml # CI pipeline ("CI")
├── docs/
│   ├── SPEC.md                 # Requirements and acceptance criteria
│   └── ARCHITECTURE.md         # This document
├── .gitignore
└── README.md
```

## 3. Application

```python
def main():
    print("Hello, World!")


if __name__ == "__main__":
    main()
```

- **`main()`** is the only unit of behavior. Keeping it in a function lets tests
  import and call it directly, so importing the module prints nothing.
- **The `__main__` guard** is the entry point for `python hello_world.py` and for
  the PyInstaller executable, which runs the module as `__main__`.
- **No dependencies:** only the standard library, so PyInstaller has nothing extra to
  bundle and the executables stay small (about 8–16 MB, almost all of it the
  bundled interpreter).

## 4. Testing

There are two test levels, run at different stages of the pipeline:

| Level | Where | What it checks |
|---|---|---|
| Unit, in-process | `test_main_prints_greeting` | Calls `main()` and captures stdout with pytest's `capsys`. Expects exactly `Hello, World!\n`. |
| Unit, as a program | `test_script_runs_as_program` | Runs `hello_world.py` in a subprocess with the current interpreter. Checks the exact stdout and that the exit code is 0 (`check=True`). |
| Executable smoke test | `build` job, each OS | Runs the PyInstaller output and checks that its stdout contains `Hello, World!`. |

`pyproject.toml` sets `testpaths = ["tests"]` and `pythonpath = ["."]`, so plain
`pytest` from the repo root finds both the tests and the module.

## 5. CI pipeline

**File:** `.github/workflows/build.yml` (workflow name: `CI`)
**Triggers:** every push to `main` and every pull request that targets `main`

```mermaid
flowchart TB
    subgraph stage1[Stage 1: quality gates, in parallel]
        lint["lint<br/>ubuntu, Py 3.11<br/>ruff check + ruff format --check"]
        t311["test (3.11)"]
        t312["test (3.12)"]
        t313["test (3.13)"]
    end
    subgraph stage2["Stage 2: build (needs: lint, test)"]
        bl["build: ubuntu-latest<br/>→ hello_world"]
        bw["build: windows-latest<br/>→ hello_world.exe"]
        bm["build: macos-latest<br/>→ hello_world → .dmg"]
    end
    lint --> bl & bw & bm
    t311 & t312 & t313 --> bl & bw & bm
```

### 5.1 `lint` job
- Runs on `ubuntu-latest` with Python 3.11.
- Installs `requirements-dev.txt`, using a pip cache keyed on that file.
- Runs `ruff check --output-format=github .`, which shows problems as inline
  annotations on the PR, then `ruff format --check .`.

### 5.2 `test` job
- A matrix over Python `3.11`, `3.12` and `3.13` on `ubuntu-latest`.
- Installs the dev requirements (cached) and runs `pytest -v`.

### 5.3 `build` job
- Has `needs: [lint, test]`, so it starts only after every lint and test job passes.
- A matrix over three OSes. Each entry defines all the per-OS values, so the steps
  themselves are the same on every OS:

  | Matrix key | Linux | Windows | macOS |
  |---|---|---|---|
  | `os` | `ubuntu-latest` | `windows-latest` | `macos-latest` |
  | `binary` | `hello_world` | `hello_world.exe` | `hello_world` |
  | `artifact_path` | `dist/hello_world` | `dist/hello_world.exe` | `dist/hello_world.dmg` |
  | `artifact_name` | `hello_world-linux` | `hello_world-windows` | `hello_world-macos-dmg` |

- All steps run in `bash`, including on Windows (Git Bash), so one script works on
  all three OSes.
- Steps:
  1. Check out the code and set up Python 3.11.
  2. Install PyInstaller (the version is not pinned; see §8).
  3. **Build:** `pyinstaller --onefile --name hello_world hello_world.py` writes the executable to `dist/`.
  4. **Smoke test:** run `./dist/<binary>` and `grep` its output for the greeting.
  5. **Package (macOS only):** copy the binary into `dmg_src/`, then run
     `hdiutil create … -format UDZO` to make a compressed `dist/hello_world.dmg`.
  6. **Upload** `artifact_path` as `artifact_name`, with `if-no-files-found: error`.

## 6. Build and packaging

| Concern | Approach |
|---|---|
| Freezing | PyInstaller `--onefile`: one self-extracting executable with the interpreter bundled in. |
| Native builds | Each OS builds its own executable on a native runner. PyInstaller can't cross-compile. |
| macOS distribution | The executable is wrapped in a UDZO (compressed) DMG with `hdiutil`, which is built into macOS. The DMG holds a bare executable, not an `.app` bundle. |
| Architectures | Whatever the runners use: x86-64 on Linux and Windows, arm64 on `macos-latest`. |
| Signing | None. macOS Gatekeeper and Windows SmartScreen will warn when the executable is opened. |

## 7. Key design decisions

| Decision | Alternatives considered | Rationale |
|---|---|---|
| Gate `build` on `lint` and `test` | Run everything in parallel | Saves the slow, most expensive OS builds (macOS especially) when a cheap check has already failed. |
| One matrix-driven build job | Separate `if: runner.os == …` steps per OS | Removes duplicated steps. Adding an OS means adding one matrix entry. |
| `bash` on every OS | `cmd` / PowerShell on Windows | One smoke-test script (`grep`) works everywhere. |
| `hdiutil` for the DMG | `create-dmg` via Homebrew | Built into macOS, needs no install, and accepts a plain source folder. `create-dmg` was given a single binary, which it doesn't support. |
| Test on Python 3.11–3.13 | One version only | Catches version-specific breakage cheaply. Builds use 3.11, the oldest supported version. |
| Pin pytest and ruff | Unpinned | A new tool release can't turn CI red on an unrelated change. |
| `main()` + `__main__` guard | Top-level `print` | Makes the code importable and testable in-process, and works the same under PyInstaller. |
| No security-scanning stage | Snyk (tried in PR #2) | Dropped because it needs an external account and a `SNYK_TOKEN` secret. |

## 8. Known limitations

- **PyInstaller is not pinned** in the build job, so a new PyInstaller release
  could change or break the build.
- **The smoke test checks a substring**, not the exact output (see SPEC §8).
- **Artifacts are temporary:** GitHub keeps workflow artifacts for a limited
  retention period (90 days by default), and nothing is published as a release.
- **Unsigned executables** trigger OS security warnings.
- **Actions use major-version tags** (`@v4`, `@v5`), not commit SHAs, and
  `actions/checkout@v4` shows a Node.js 20 deprecation warning.

## 9. Extending the system

| Goal | Where to change |
|---|---|
| Change the program's behavior | `hello_world.py`, with matching tests in `tests/` and an update to SPEC.md |
| Add a supported Python version | The `test` job's `python-version` matrix in `build.yml` |
| Add a target OS or architecture | Add an entry to the `build` matrix with `os`, `binary`, `artifact_path` and `artifact_name` |
| Publish releases | Add a job triggered by `push: tags: ['v*']` that downloads the build artifacts and attaches them to a GitHub Release |
| Add a lint rule set | `[tool.ruff.lint] select` in `pyproject.toml` |
