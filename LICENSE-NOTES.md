# Licensing

This repository contains a patch for Cygwin/newlib sources plus some tooling and
documentation. The terms follow the upstream files the patch touches. Upstream's
`winsup/CYGWIN_LICENSE` says:

> Unless stated otherwise, the sources under the cygwin subdirectory, as well as
> the sources under the cygserver subdirectory linked into the Cygwin DLL, are
> licensed under the Lesser Gnu Public License, version 3 or (at your option) any
> later version (LGPLv3+). See the COPYING.LIB file for the exact wording of that
> license.
>
> Unless stated otherwise, the sources under the cygserver subdir not linked into
> the Cygwin DLL, as well as the sources under the lsaauth and the utils
> subdirectories are licensed under the Gnu Public License, version 3 or (at your
> option) any later version (GPLv3+). See the COPYING file for the exact wording
> of that license.
>
> Parts of the sources in any subdirectory are licensed using a BSD-like
> license. The affected source files contain explicit copyright notices to that
> effect.

## What is covered by which license

| Path | License |
| --- | --- |
| `patches/0001-*.patch`, hunks in `winsup/cygwin/**` | **LGPL-3.0-or-later** (inherited from the patched sources) |
| `patches/0001-*.patch`, hunks in `winsup/utils/Makefile.am` and `winsup/cygserver/Makefile.am` | **GPL-3.0-or-later** (inherited from those files) |
| `scripts/*`, `docs/*`, `README.md`, `LICENSE-NOTES.md` | **LGPL-3.0-or-later** (original work, same terms for simplicity) |
| release asset `cygwin-3.6.12-win7-src.tar.gz` | the upstream tree shipped as-is — see its `COPYING`, `COPYING.LIB` and `COPYING.NEWLIB` |
| release asset `cygwin1.dll`, `cygwin1.dbg` | GPL-3.0-or-later / LGPL-3.0-or-later mix as above; the corresponding source is the source tarball |

License texts:

* [`LICENSE`](LICENSE) — GNU Lesser General Public License v3.0, identical to
  upstream `winsup/COPYING.LIB`.
* [`LICENSE.GPL`](LICENSE.GPL) — GNU General Public License v3.0, identical to
  upstream `winsup/COPYING`.

LGPL-3.0 incorporates GPL-3.0 by reference, which is why both texts are shipped.

## Not changed by this repository

* The newlib / libgloss parts of the source tree keep their own (mostly
  permissive, BSD-style) licenses, listed in `COPYING.NEWLIB`. The patch does not
  touch them.
* Programs *compiled against* `cygwin1.dll` are not affected by the license of
  the DLL — that is the Cygwin linking exception, documented by the Cygwin
  project. Nothing here changes it.

## Upstream

Cygwin: <https://cygwin.com/> — sources:
<https://sourceware.org/git/newlib-cygwin.git>. This repository is not affiliated
with, nor endorsed by, the Cygwin maintainers.
