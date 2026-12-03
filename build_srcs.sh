# The source lists, shared by build.sh and the test scripts.
# the plugin: the engine, and Rafael Cruz's 20 machines translated to C (src/machines, tools/gen_machines.py)
PLUGIN_SRCS="src/core.c src/seq.c src/ui.c src/factory.c src/store.c src/engine.c src/machines/machines.c src/machines/machines_gen.c"
INCS="-Isrc"
