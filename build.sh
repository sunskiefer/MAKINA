#!/usr/bin/env bash
# Build MAKINA for MPC OS (armv7-a hard-float, glibc <= 2.31 so it also loads on MPC OS 2.x).
#   ./build.sh                     (MPC_VST=../mpc-vst-plugins to use another framework checkout)
# Needs: python3 + Pillow, numpy and scipy, a host gcc (for shadow_art), and Zig (pip install ziglang). No Docker.
# Output: build/package/L'Cronx - VST - MAKINA/  (skin + makina.so)
# The machines' C (src/machines/machines_gen.c) is committed; to make it again from Rafael Cruz's repository:
#   python3 tools/gen_machines.py <Machinedrum-USR-byDrelva> && python3 tools/gen_factory.py <Machinedrum-USR-byDrelva>
set -euo pipefail
cd "$(dirname "$0")"
MPC_VST="${MPC_VST:-$PWD/third_party/mpc-vst-plugins}"
ZIG="${ZIG:-python3 -m ziglang}"
NAME="L'Cronx - VST - MAKINA"
. ./build_srcs.sh
python3 tools/gen_params.py
python3 tools/pages.py --write

mkdir -p build/tools build/arm
[ -x build/tools/shadow_art ] || gcc -O2 -w -I"$MPC_VST/tools/vendor/force-shadow/tools" -x c -o build/tools/shadow_art "$MPC_VST/tools/shadow_art.c" -lm
rm -rf build/skin
SHADOW_ART="$PWD/build/tools/shadow_art" \
  python3 "$MPC_VST/tools/gen_vst.py" vst.json 2>&1 | grep -v -e "TOUCH" -e "EDGE" -e "MODULE_DIR" || true
[ -f build/params.h ] && [ -d "build/skin/$NAME/Plugin Skins" ]
python3 tools/skin.py "build/skin/$NAME/Plugin Skins"            # the three pages from the panel's pictures and the user's layout
# touch boxes, edges, Q-Links, as MPC loads it. Controls sit where the user's layout puts them: two touch boxes that
# share a corner of up to 4 x 4 px are reported and left there; anything else stops the build.
python3 - "$MPC_VST/tools" "build/skin/$NAME" <<'PY'
import re, sys
sys.path.insert(0, sys.argv[1])
import skin_check
bad = []
for f in sorted(set(re.sub(r"^[^:]*: ", "", x) for x in skin_check.check(sys.argv[2]))):
    m = re.search(r"overlap by ([\d.]+)x([\d.]+) px", f)
    if f.startswith("TOUCH") and m and float(m.group(1)) <= 4 and float(m.group(2)) <= 4:
        print("skin note (left as placed):", f)
    else:
        bad.append(f)
for f in bad:
    print("skin:", f)
sys.exit(1 if bad else 0)
PY

TGT="-target arm-linux-gnueabihf.2.31 -mcpu=generic+v7a+vfp3d16-d32-neon+thumb2 -ffp-contract=off"
COMMON="-O2 -fPIC -fvisibility=hidden -ffunction-sections -fdata-sections -DNDEBUG -w -std=gnu11"
OBJS=""
for f in $PLUGIN_SRCS src/wrapper/vst2_wrap.c; do
  o="build/arm/$(echo "$f" | tr / _).o"
  $ZIG cc $TGT $COMMON -Ibuild -I"$MPC_VST/wrapper" $INCS -c "$f" -o "$o"
  OBJS="$OBJS $o"
done
printf '{\n  global: VSTPluginMain;\n  local: *;\n};\n' > build/arm/exports.map
$ZIG cc $TGT -shared -fPIC -Wl,--no-undefined -Wl,--version-script=build/arm/exports.map -Wl,--gc-sections -Wl,-s \
  $OBJS -lm -ldl -lpthread -o build/arm/makina.so
PKG="build/package/$NAME"
rm -rf build/package && mkdir -p "$PKG"
cp -r "build/skin/$NAME/." "$PKG/"
cp build/arm/makina.so "$PKG/"
echo "-> $PKG"
