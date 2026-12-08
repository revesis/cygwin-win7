# cygwin-win7

Cygwin **3.6.12** (`cygwin-3_6-branch` @ `fd727c66d`) built so that `cygwin1.dll`
loads and runs natively on **Windows 7 SP1 x64**.

Upstream dropped Windows 7 and Windows 8 support in Cygwin 3.5 (series of
commits from 2022-11-15). This repository contains a single patch that puts the
runtime capability detection back and removes the hard Windows 8/8.1
dependencies that were introduced afterwards, so the current 3.6 sources build
into a working Win7 binary. `cygwin-3_4-branch` (3.4.11) remains the last
officially Win7-capable release — this is the "what if 3.6 still supported it"
port.

* Patch: [`patches/0001-Restore-Windows-7-8-support-Win7-port-of-Cygwin-3.6.patch`](patches/0001-Restore-Windows-7-8-support-Win7-port-of-Cygwin-3.6.patch)

Prebuilt artefacts of the verified build (DLL, unstripped DLL, an overlay tarball
and the complete patched source tree) are attached to
[release `v3.6.12-win7`](https://github.com/revesis/cygwin-win7/releases/tag/v3.6.12-win7).
* Build instructions + pitfalls: [`docs/BUILD.md`](docs/BUILD.md)
* Verification (import-table audit + runtime tests): [`docs/VERIFICATION.md`](docs/VERIFICATION.md)

## What the patch does

**1. Reverts the "drop Windows 7/8 support" series** (adapted to 3.6 sources):

| Area | Restored |
|---|---|
| `wincap.cc/.h` | `wincap_7`, `wincap_8` entries and the flags `needs_query_information`, `has_precise_system_time`, `has_microsoft_accounts`, `has_broken_whoami`, `has_query_process_handle_info`, `has_broken_attach_console`, `cons_need_small_input_record_buf`, plus `def_guard_pages` / `mmap_storage_high` |
| `wincapc::init()` | picks `wincap_7` (6.1), `wincap_8` (6.2/6.3), `wincap_8_1` or a Win10/11 entry instead of unconditionally using Win8.1 |
| `memory_layout.h` | `MMAP_STORAGE_HIGH` is a runtime value again (44-bit address space up to Win8, 48-bit from 8.1) |
| `path.cc`, `cygheap.h` | legacy FAST_CWD handling: `FAST_CWD_OLD/7/8`, version detection, `SetVersionFromPointer` |
| `times.cc`, `clock.cc` | `GetSystemTimePreciseAsFileTime` (Win8+) falls back to `GetSystemTimeAsFileTime` / `GetTickCount` |
| `fhandler/pty.cc`, `fhandler/termios.cc` | the `cygwin-console-helper` process that works around broken `AttachConsole` on Win7 |
| `fhandler/console.cc` | small console input record buffer workaround |
| `uinfo.cc`, `flock.cc` | Microsoft-account detection, pre-Win8 console handle check |

**2. Removes Windows 8+ dependencies that 3.6 added (not present in 3.4):**

| API | DLL / since | Why it matters | Fix |
|---|---|---|---|
| `PrefetchVirtualMemory` | kernel32 / Win8.1 | **static import** ⇒ the DLL would not even load on Win7 (`posix_madvise`) | autoload (`LoadDLLfuncEx`) |
| `RtlWaitOnAddress`, `RtlWakeAddressSingle` | ntdll / Win8 | static import in the new single-step workaround (`exceptions.cc`) | `GetProcAddress` at runtime, workaround skipped when unavailable |
| `GetSystemTimePreciseAsFileTime` | kernel32 / Win8 | static import after the capability flag was removed | autoload |

**3. Build fixes** for gcc 13 + the w32api headers of the 2023-11 Cygwin
release: drop `-Werror`, add `-Wno-narrowing`.

## Verification

The DLL's import table is audited against the export table of the *actual*
`kernel32.dll` / `ntdll.dll` of a Windows 7 SP1 box — all 237 kernel32 and
130 ntdll imports exist there (`scripts/verify-win7-imports.py`).

Runtime, on Windows 7 SP1 x64:

```
uname        → CYGWIN_NT-6.1-7601 3.6.12-api-357.x86_64
fork/exec, pipes, socketpair, select, pthreads          ok
PTY: script(1), python pty.fork()                       ok
console: tty → /dev/cons0, mintty.exe starts            ok
gcc 13.2.1 compile/link/run, /proc, ps, symlinks, stat  ok
```

## License

LGPL-3.0-or-later (GPL-3.0-or-later for the hunks that touch `winsup/utils` and
`winsup/cygserver`), following the licensing of the patched Cygwin sources itself
— see [`LICENSE-NOTES.md`](LICENSE-NOTES.md). Texts: [`LICENSE`](LICENSE)
(LGPLv3, identical to upstream `winsup/COPYING.LIB`) and
[`LICENSE.GPL`](LICENSE.GPL) (GPLv3, upstream `winsup/COPYING`).

## Status / limitations

* Not a full regression: Cygwin's own testsuite, cygserver, sshd and third
  party packages were not exercised.
* Built with `--with-cross-bootstrap`, so the MinGW-built helpers
  (`cygcheck`, `strace`, `dumper`, `ldh`) are not rebuilt — the ones shipped
  with the installed Cygwin 3.4.x keep working.
* `std::iostream` crashes on this particular install; it does the same with
  the stock 3.4.10/3.4.11 DLL, so it is unrelated to this patch.
* Do not run `setup-x86_64.exe` on such an installation — it replaces
  `bin\cygwin1.dll` with the upstream (Win10+) build.
