#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Audit the import table of a PE binary against the DLLs of the running system.

Cygwin 3.6 statically imports a few functions that only exist on Windows 8/8.1+
(`PrefetchVirtualMemory`, `RtlWaitOnAddress`, ...).  On Windows 7 such an import
makes the whole DLL fail to load, so the check below is the first thing to run
after a build: every function imported from kernel32.dll / ntdll.dll must exist
in the export table of *this* machine's kernel32.dll / ntdll.dll.

Run it inside Cygwin (needs `objdump` and python3):

    python3 verify-win7-imports.py /bin/cygwin1.dll      # or new-cygwin1.dll

Exit code 0 = all imports resolvable, 1 = something is missing on this system.
"""

import os
import re
import subprocess
import sys

CHECKED_DLLS = ("kernel32.dll", "ntdll.dll")


def objdump(path):
    return subprocess.run(["objdump", "-p", path], capture_output=True,
                          text=True, errors="replace", check=True).stdout


def imports(path):
    """{dll_name_lower: set(funcname)} for the named imports of a PE file."""
    result, current = {}, None
    for line in objdump(path).splitlines():
        m = re.match(r"\s*DLL Name: (\S+)", line)
        if m:
            current = m.group(1).lower()
            result.setdefault(current, set())
            continue
        # vma  Hint/Ord  MemberName  [Bound-To]
        m = re.match(r"\s*[0-9a-f]+\s+[0-9a-f]+\s+(\w+)(\s+\S+)?\s*$", line)
        if m and current:
            result[current].add(m.group(1))
    return result


def exports(path):
    """Names in the export table of a DLL."""
    names, inside = set(), False
    for line in objdump(path).splitlines():
        if "[Ordinal/Name Pointer] Table" in line:
            inside = True
            continue
        if inside:
            if line.startswith("["):        # next section of the dump
                inside = False
                continue
            m = re.match(r"^\s*\[\s*\d+\]\s+(\S+)\s*$", line)
            if m:
                names.add(m.group(1))
    return names


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "/bin/cygwin1.dll"
    sysdir = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    print("target : %s" % target)
    print("system : %s" % sysdir)

    imp = imports(target)
    missing_total = 0
    for dll, funcs in sorted(imp.items()):
        if dll in CHECKED_DLLS:
            path = os.path.join(sysdir, dll)
            avail = exports(path)
            missing = sorted(f for f in funcs if f not in avail)
            status = "OK" if not missing else "MISSING"
            print("\n%-14s %4d imports  -> %s" % (dll, len(funcs), status))
            for f in missing:
                print("    %s" % f)
            missing_total += len(missing)
        else:
            print("\n%-14s %4d imports  (not checked)" % (dll, len(funcs)))

    if missing_total:
        print("\nFAIL: %d imported function(s) do not exist on this system"
              % missing_total)
        return 1
    print("\nAll kernel32/ntdll imports are available on this system.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
