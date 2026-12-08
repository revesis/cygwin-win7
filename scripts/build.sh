#!/bin/sh
# SPDX-License-Identifier: LGPL-3.0-or-later
# Build the patched Cygwin inside an existing Cygwin installation.
# Adjust the three paths below; run it from a Cygwin shell:
#
#     sh scripts/build.sh
#
# See docs/BUILD.md for the reasoning behind every step.
set -e

SRC=${SRC:-/d/src/newlib-cygwin}	# this repository's patch applied here
BUILD=${BUILD:-/d/build}		# out-of-tree build directory
STAGE=${STAGE:-/d/stage}		# DESTDIR for "make install"

# 1. winsup/configure is generated, without it only newlib gets built
[ -f "$SRC/winsup/configure" ] || (cd "$SRC/winsup" && sh ./autogen.sh)

# 2. configure and sanity-check the result
mkdir -p "$BUILD"
cd "$BUILD"
[ -f Makefile ] || "$SRC/configure" \
	--prefix=/usr --exec-prefix=/usr --sysconfdir=/etc --localstatedir=/var \
	--target=x86_64-pc-cygwin --host=x86_64-pc-cygwin \
	--disable-doc --disable-dumper --with-cross-bootstrap

grep -q '^TARGET_CONFIGDIRS = newlib winsup$' Makefile || {
	echo "TARGET_CONFIGDIRS is wrong (flaky spawn?) - re-run configure" >&2
	exit 1
}

# 3. build; spawn failures happen on Windows 7, so retry with -k
n=0
until make -k -j8; do
	n=$((n + 1))
	[ "$n" -lt 40 ] || { echo "build keeps failing" >&2; exit 1; }
	echo "retry $n"
done

# 4. install - twice, because newlib's libc/libm/libg overwrite winsup's
rm -rf "$STAGE"
make -k -j8 install DESTDIR="$STAGE" tooldir=/usr
make -j8 -C x86_64-pc-cygwin/winsup install DESTDIR="$STAGE" tooldir=/usr
strip --strip-debug "$STAGE/usr/bin/cygwin1.dll"

# 5. the decisive check
python3 "$(dirname "$0")/verify-win7-imports.py" \
	"$STAGE/usr/bin/cygwin1.dll"

echo
echo "staged install: $STAGE"
echo "install it into a *copy* of an existing root (see docs/BUILD.md, step 5)"
