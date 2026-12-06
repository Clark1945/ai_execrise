#!/usr/bin/env bash
# 相關性判斷定案之後才寫的案例，用來驗收。用法: bash eval/real/generate_new.sh
set -u
OUT="$(cd "$(dirname "$0")" && pwd)/new"
WORK=/tmp/log-assistant-new
rm -rf "$WORK"; mkdir -p "$WORK" "$OUT"; cd "$WORK" || exit 1
run() { local name=$1; shift; timeout 60 "$@" </dev/null >"$OUT/$name.log" 2>&1; echo "$name exit=$?"; }

printf '`include "defs.vh"\nmodule top; endmodule\n' > inc.v
printf 'module top(input a, output y); assign y = a; endmodule\n' > ok.v
cp ok.v locked.v; chmod 000 locked.v
printf 'module top; wire a; wire a; endmodule\n' > dup.v
printf 'module top; ghost u0(); endmodule\n' > ghost.v
printf 'module top(input en, input d, output reg q);\n always @* if (en) q = d;\nendmodule\n' > latch.v
mkdir ro; chmod 555 ro
printf 'ly = RBA::Layout::new\nly.create_cell("TOP")\nly.write($out)\n' > write.rb
printf 'x = 1 / 0\n' > zero.rb
printf 'box 1\nquit -noprompt\n' > args.tcl
printf '.subckt inv in out vdd vss\nM1 out in vss vss nfet w=1u l=0.15u\nM2 out in vdd vdd pfet w=2u l=0.15u\n.ends\n' > a.spice
sed 's/^.ends/M3 out in vss vss nfet w=1u l=0.15u\n.ends/' a.spice > extra.spice
: > setup.tcl

run iverilog_include   iverilog -o x.vvp inc.v
run iverilog_duplicate iverilog -o x.vvp dup.v
run iverilog_ghost     iverilog -o x.vvp ghost.v
run vvp_nofile         vvp no_such.vvp
run yosys_permission   yosys -q -p "read_verilog locked.v"
run yosys_badcommand   yosys -q -p "no_such_command"
run yosys_latch        yosys -q -p "read_verilog latch.v; proc; select -assert-none t:\$dlatch"
run yosys_memory       bash -c 'ulimit -v 30000; yosys -q -p "read_verilog ok.v; synth"'
run klayout_readonly   klayout -b -r write.rb -rd out=ro/x.gds
run klayout_diskfull   klayout -b -r write.rb -rd out=/dev/full
run klayout_zerodiv    klayout -b -r zero.rb
run magic_args         magic -dnull -noconsole -T minimum args.tcl
run netgen_devices     netgen-lvs -batch lvs "a.spice inv" "extra.spice inv" setup.tcl "$WORK/comp.out"
chmod 755 ro
