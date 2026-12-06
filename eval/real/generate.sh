#!/usr/bin/env bash
# 用開源 EDA 工具產生真實輸出。錯誤是刻意製造的。
# 用法 (Linux/WSL): bash eval/real/generate.sh
set -u
OUT="$(cd "$(dirname "$0")" && pwd)"
WORK=/tmp/log-assistant-eda
rm -rf "$WORK"; mkdir -p "$WORK" "$OUT/dev" "$OUT/holdout"; cd "$WORK" || exit 1

run() {  # run <組別/名稱> <指令...>；工具失敗是預期行為
    local name=$1; shift
    timeout 60 "$@" </dev/null >"$OUT/$name.log" 2>&1
    echo "$name exit=$?"
}

cat > good.v <<'V'
module top(input clk, input a, input b, output reg y);
  always @(posedge clk) y <= a & b;
endmodule
V
printf 'module top(input a, output y);\n  assign y = a &\nendmodule\n' > syntax.v
printf 'module top(input a, output y);\n  missing_cell u0(.i(a), .o(y));\nendmodule\n' > nomod.v
printf 'module top(input a, output y);\n  assign y = undeclared_net;\nendmodule\n' > undecl.v
printf 'module top(input a, input b, output y);\n  assign y = a;\n  assign y = b;\nendmodule\n' > multi.v
cat > tb.v <<'V'
module tb;
  initial begin
    $display("simulation start");
    $error("checker mismatch: expected 1 got 0");
    $fatal(1, "stop after checker failure");
  end
endmodule
V
cat > width.v <<'V'
module sub(input [7:0] d, output [7:0] q); assign q = d; endmodule
module top(input [3:0] a, output [7:0] y);
  sub u0(.d(a), .q(y));
endmodule
V

# 版圖：一條太窄的 M1、兩塊距離太近的 M1
cat > mk.rb <<'R'
ly = RBA::Layout::new
ly.dbu = 0.001
top = ly.create_cell("TOP")
m1 = ly.layer(31, 0)
top.shapes(m1).insert(RBA::Box::new(0, 0, 50, 1000))
top.shapes(m1).insert(RBA::Box::new(200, 0, 600, 1000))
top.shapes(m1).insert(RBA::Box::new(650, 0, 1000, 1000))
ly.write("top.gds")
R
cat > check.drc <<'R'
source($input)
report("demo DRC", $report)
m1 = input(31, 0)
m1.width(0.1.um).output("M1.W.1", "M1 width < 0.1um")
m1.space(0.1.um).output("M1.S.1", "M1 space < 0.1um")
R
printf 'source($input)\nm1 = input(31, 0)\nm1.no_such_check(0.1.um).output("X")\n' > bad.drc
klayout -b -r mk.rb >/dev/null 2>&1

inv() {  # inv <檔名> <nmos 寬度> <pmos 的 drain 節點>
    cat > "$1" <<S
.subckt inv in out vdd vss
M1 out in vss vss nfet w=$2 l=0.15u
M2 $3 in vdd vdd pfet w=2u l=0.15u
.ends
S
}
inv a.spice 1u out
inv same.spice 1u out
inv open.spice 1u floating
inv wide.spice 3u out
: > setup.tcl
NETGEN=/usr/lib/netgen/bin/netgen
lvs() { run "$1" netgen-lvs -batch lvs "$2 inv" "$3 inv" setup.tcl "$WORK/comp.out"; }

printf 'drc style\nload no_such_cell\nnot_a_command\nquit -noprompt\n' > m1.tcl
printf 'tech load no_such_tech\ngds read no_such.gds\nquit -noprompt\n' > m2.tcl

# --- dev：可以拿來調整 parser ---
run dev/yosys_ok        yosys -p "read_verilog good.v; synth -top top; stat"
run dev/yosys_syntax    yosys -p "read_verilog syntax.v"
run dev/yosys_nomodule  yosys -p "read_verilog nomod.v; hierarchy -check -top top"
run dev/iverilog_syntax iverilog -o x.vvp syntax.v
iverilog -g2012 -o tb.vvp tb.v
run dev/vvp_fatal       vvp tb.vvp
run dev/klayout_drc     klayout -b -r check.drc -rd input=top.gds -rd report=drc.lyrdb
run dev/klayout_nofile  klayout -b -r check.drc -rd input=no_such.gds -rd report=drc.lyrdb
run dev/magic_badcmd    magic -dnull -noconsole -T minimum m1.tcl
lvs dev/netgen_match    a.spice same.spice
lvs dev/netgen_open     a.spice open.spice

# --- holdout：只用來回報成績，不可拿來調整規則 ---
run holdout/yosys_nofile      yosys -p "read_verilog no_such.v"
run holdout/yosys_multidriver yosys -p "read_verilog multi.v; synth -top top; check -assert"
run holdout/iverilog_undecl   iverilog -o x.vvp undecl.v
run holdout/iverilog_width    iverilog -Wall -o x.vvp width.v
run holdout/klayout_badrule   klayout -b -r bad.drc -rd input=top.gds
run holdout/klayout_diskfull  klayout -b -r check.drc -rd input=top.gds -rd report=/dev/full
run holdout/magic_notech      magic -dnull -noconsole -T minimum m2.tcl
lvs holdout/netgen_property   a.spice wide.spice
lvs holdout/netgen_nofile     a.spice no_such.spice
