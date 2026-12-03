#!/usr/bin/env bash
# MAKINA's offline tests (host builds of the engine, for testing only; the plugin itself is built for the Force by build.sh):
#   1. every translated machine against Rafael Cruz's simulator, sample for sample (needs his repository: USR=<path>)
#   2. the engine: every knob, fader and send reaches the parameter its name shows; every machine sounds; every SHIFT
#      function does what its label says; MPC's transport; the project round-trips; every kit plays
#   3. the framework's host test through the real wrapper (names, stepping, notes, chunk, programs, two threads)
set -euo pipefail
cd "$(dirname "$0")/.."
. ./build_srcs.sh
MPC_VST="${MPC_VST:-$PWD/third_party/mpc-vst-plugins}"
mkdir -p build/host
SAN="-fsanitize=address,undefined -fno-omit-frame-pointer -g -O1"
if [ -n "${USR:-}" ]; then
  cc -O2 -w test/mk_test.c src/machines/machines_gen.c src/machines/machines.c -lm -o /tmp/mk_test
  python3 test/difftest.py "$USR"
fi
gcc $SAN -w -Isrc -I"$MPC_VST/wrapper" test/engine_test.c $PLUGIN_SRCS -lm -o build/host/engine_test
./build/host/engine_test
python3 "$MPC_VST/tools/gen_vst.py" vst.json --params-h > /dev/null
OBJS=""
for f in $PLUGIN_SRCS src/wrapper/vst2_wrap.c "$MPC_VST/tools/host_test.c"; do
  o="build/host/$(echo "$f" | tr / _).o"; gcc $SAN -std=gnu11 -w -Ibuild -I"$MPC_VST/wrapper" $INCS -c "$f" -o "$o"; OBJS="$OBJS $o"
done
gcc $SAN $OBJS -lm -ldl -lpthread -o build/host/host_test
./build/host/host_test | tail -3
