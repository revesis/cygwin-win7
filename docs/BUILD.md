# Building the patched Cygwin on Windows 7

The build is done *with an existing Cygwin installation* (bootstrap in place).
These are the exact steps that produced the verified `3.6.12-api-357` DLL on a
Windows 7 SP1 x64 box with the stock Cygwin **3.4.10** toolchain
(gcc 13.2.1, binutils 2.41, make 4.4.1, bison, flex, perl, python3.9).

```
D:\src\newlib-cygwin     source tree (branch below)
D:\build                 out-of-tree build directory
D:\stage                 `make install DESTDIR=...` tree
```

## 1. Get the sources

```bash
git config --global core.autocrlf false      # IMPORTANT, see pitfall 1
git clone --filter=blob:none --single-branch --branch cygwin-3_6-branch \
    https://sourceware.org/git/newlib-cygwin.git newlib-cygwin
cd newlib-cygwin
git am /path/to/0001-Restore-Windows-7-8-support-Win7-port-of-Cygwin-3.6.patch
```

The patch applies on top of `fd727c66d` (2026-12-08).

## 2. Generate `winsup/configure`

`winsup/configure` is **not** in git (it is generated), and without it the
top-level configure silently builds only newlib and no DLL at all:

```bash
cd winsup && sh ./autogen.sh && cd ..
```

## 3. Configure

```bash
mkdir -p /d/build && cd /d/build
/d/src/newlib-cygwin/configure \
    --prefix=/usr --exec-prefix=/usr --sysconfdir=/etc --localstatedir=/var \
    --target=x86_64-pc-cygwin --host=x86_64-pc-cygwin \
    --disable-doc --disable-dumper --with-cross-bootstrap
```

* `--disable-doc` — needs `docbook2x`/`xmlto`.
* `--disable-dumper` — needs `libbfd.a` (binutils-devel).
* `--with-cross-bootstrap` — skips `winsup/utils/mingw` (needs a
  `x86_64-w64-mingw32` toolchain).

Then **check the result** — a flaky spawn (see pitfall 4) can corrupt it:

```bash
grep 'TARGET_CONFIGDIRS = ' Makefile      # must be: newlib winsup
```

## 4. Build / install

```bash
make -k -j8
make -k -j8 install DESTDIR=/d/stage tooldir=/usr
# re-run the winsup install: newlib's install overwrites libc.a/libm.a/libg.a
make -j8 -C x86_64-pc-cygwin/winsup install DESTDIR=/d/stage tooldir=/usr
strip --strip-debug /d/stage/usr/bin/cygwin1.dll     # 24.7 MB -> 3.9 MB
```

Expected staged layout (the Cygwin distribution layout):

```
stage/usr/bin/cygwin1.dll + utils      stage/usr/include/...      (cygwin-devel)
stage/usr/lib/libcygwin.a 1.4 MB       stage/lib -> (nothing)
stage/usr/lib/libc.a 381 KB            stage/usr/lib/libg.a -> libcygwin.a
stage/usr/sbin/cygserver.exe           stage/etc/defaults/etc/cygserver.conf
```

## 5. Install into a copy, test, then swap

Never overwrite the DLL of the installation you are currently running:

```bash
robocopy C:\cygwin64 C:\cygwin64.new /E
cp -a stage/usr/bin/.     /c/cygwin64.new/bin/
cp -a stage/usr/lib/.     /c/cygwin64.new/lib/
cp -a stage/usr/include/. /c/cygwin64.new/usr/include/
cp -a stage/usr/sbin/.    /c/cygwin64.new/usr/sbin/
cp -a stage/usr/share/.   /c/cygwin64.new/usr/share/
cp -a stage/etc/.         /c/cygwin64.new/etc/
cp -a /c/cygwin64.new/lib/libcygwin.a /c/cygwin64.new/lib/libg.a   # see pitfall 6

/c/cygwin64.new/bin/bash.exe -lc 'uname -a'                        # 3.6.12
```

`/usr/bin` and `/usr/lib` are *automounts* of `<root>\bin` and `<root>\lib`
(`mount` shows them as `type ntfs (binary,auto)`), so the staging `usr/bin`
must be copied into `bin`.

Finally (with **no** Cygwin process running):

```bat
mv C:\cygwin64 C:\cygwin64.3.4.11
mv C:\cygwin64.new C:\cygwin64
```

A directory whose `cygwin1.dll` is mapped cannot be deleted; rename the DLLs
first (`ren x.exe x.exe.bak`) because Windows allows renaming a mapped image
but denies deleting it (`Access is denied`).

## Pitfalls hit on the way

1. **CRLF** — cloning with `core.autocrlf=true` (the Git for Windows default)
   gives `configure: line 14: $'\r': command not found`. Clone with
   `core.autocrlf=false`, or `git config core.autocrlf false` + re-checkout
   *before* editing anything.
2. **`winsup/configure` missing** — see step 2.
3. **Missing host tools** — `patch` (generates
   `winsup/cygwin/localtime.patched.c`) and `shilka` (from the *cocom*
   package, generates `winsup/cygwin/devices.cc`). They are not part of a
   minimal Cygwin install; grab
   `patch-2.7.6-17.tar.xz` and `cocom-0.996-2.tar.xz` from a Cygwin mirror and
   unpack them into the Cygwin root (`usr/bin/...` → `C:\cygwin64\bin\...`).
4. **Flaky `spawn: Invalid argument`** — on this box roughly 0.5% of process
   spawns fail under `-j8`, which aborts compiles and can even corrupt the
   top-level `configure` result (it once put the non-existent `libgcc` into
   `TARGET_CONFIGDIRS`). Use `make -k` and simply re-run until it exits 0;
   verify `TARGET_CONFIGDIRS` after every configure.
5. **gcc 13 vs. older w32api headers** — `-Werror=array-bounds`,
   `-Werror=overloaded-virtual` and hard `-Wnarrowing` errors from
   `intrin-impl.h`. The patch removes `-Werror` and adds `-Wno-narrowing` in
   `winsup/{cygwin,cygserver,utils}/Makefile.am`.
6. **Install order** — `make install` lets newlib's `libc.a`/`libm.a`/`libg.a`
   overwrite winsup's versions. Re-run the winsup install afterwards (step 4).
7. **`tooldir`** — with plain `--prefix=/usr` headers land in
   `/usr/x86_64-pc-cygwin/include`; pass `tooldir=/usr` at install time to get
   the `/usr/include` + `/usr/lib` layout the distribution uses.
