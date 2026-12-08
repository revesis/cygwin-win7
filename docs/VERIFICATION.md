# Verification

Everything below was run on **Windows 7 SP1 x64** (`NT 6.1.7601`) with the
patched DLL installed as `C:\cygwin64\bin\cygwin1.dll`.

## 1. Import-table audit (the decisive check)

A statically imported function that the OS does not provide makes the **whole
DLL fail to load** ("The procedure entry point ... could not be located"), long
before any Cygwin code runs. Cygwin 3.6 had three such imports:

| DLL | Function | Available since |
|---|---|---|
| kernel32 | `PrefetchVirtualMemory` | Windows 8.1 |
| ntdll | `RtlWaitOnAddress` | Windows 8 |
| ntdll | `RtlWakeAddressSingle` | Windows 8 |

`GetSystemTimePreciseAsFileTime` (kernel32, Windows 8) had the same problem
after the capability flag was removed.

All four are now loaded on demand (autoload / `GetProcAddress`) and the
corresponding feature is compiled out at runtime when the API is unavailable.

Audit result of the built DLL:

```
$ python3 scripts/verify-win7-imports.py /bin/cygwin1.dll
target : /bin/cygwin1.dll
system : C:\Windows/System32

kernel32.dll    237 imports  -> OK

ntdll.dll       130 imports  -> OK

All kernel32/ntdll imports are available on this system.
```

The script compares the binary's imports with the export tables of the *local*
`kernel32.dll` / `ntdll.dll`; run it on a Windows 10 box as a cross-check and
it will not report anything either. If you patch more code, keep this at 0 —
otherwise the DLL is simply unloadable on Win7.

## 2. Runtime tests

```
$ uname -srvm
CYGWIN_NT-6.1-7601 3.6.12-api-357.x86_64 2026-12-08 11:44 UTC x86_64

# process creation / signal plumbing
$ for i in $(seq 50); do echo x | cat > /dev/null || echo FAIL; done      # 50 pipes
$ /bin/sh -c 'for i in 1 2 3; do /bin/true; done'; echo exec-ok
$ python3 -c 'import os,sys
p=os.fork()
if p==0: sys.exit(3)
print("fork rc:", os.waitpid(p,0)[1]>>8)'                                 # fork rc: 3

# sockets / select
$ python3 -c 'import socket;a,b=socket.socketpair();a.send(b"hi");print(b.recv(2))'
b'hi'
$ python3 -c 'import select,socket;a,b=socket.socketpair();a.send(b"z");print(bool(select.select([b],[],[],5)[0]))'
True

# threads
$ cat > t.c <<'EOF'
#include <stdio.h>
#include <pthread.h>
static void *T(void *a) { *(int *)a = 7; return 0; }
int main(void){ pthread_t t; int x = 0;
  pthread_create(&t,0,T,&x); pthread_join(t,0);
  printf("pthread ok, x=%d\n", x); return 0; }
EOF
$ gcc -o t.exe t.c && ./t.exe
pthread ok, x=7

# PTY layer (new pty/no-ConPTY code path)
$ script -q -c "echo pty-ok" /dev/null
pty-ok
$ python3 -c "import pty,os;pid,fd=pty.fork()
if pid==0: os.execv('/bin/echo',['echo','pty-fork-ok'])
print(os.read(fd,100))"
b'pty-fork-ok\r\n'

# console (/dev/cons0) — run from a real console window
$ bash -c 'tty; uname -s'
/dev/cons0
CYGWIN_NT-6.1-7601

# procfs / ps / misc
$ ps -ef | head -3
$ stat -c '%i %s %n' /bin/cygwin1.dll
7318349394804260 3892523 /bin/cygwin1.dll
$ ln -sf /tmp/x /tmp/y && readlink /tmp/y
/tmp/x
```

Also checked manually: `mintty.exe` starts, `python3`, `perl`, `ssh`/`openssl`
report their versions, `cygcheck` (the 3.4.x native build) still runs.

## 3. What is *not* verified

* Cygwin's own testsuite (`make check`, `winsup.api`) was not run.
* `cygserver`, `sshd` and third-party packages were not exercised.
* The Win7-only code paths that need exotic hardware/console setups
  (`has_broken_attach_console` helper process, processor groups) were only
  smoke-tested indirectly.
* Upgrading an existing installation with `setup-x86_64.exe` will replace
  `cygwin1.dll` with the stock (Windows 10+) build — don't do it.
