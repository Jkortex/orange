#!/usr/bin/env bash
# 运行复现命令 N 次，统计症状标记出现次数。
# 环境变量: REPRO_CMD(必填), EXPECT_MARKER(必填), ATTEMPTS(默认5), DEBUG_DIR,
#           ALLOW_NONZERO_EXIT(默认0；为1时 --expect none 允许非零退出码)
# 用法: run-repro-check.sh [--expect bug|none] [--attempts N] [--outdir DIR] [--timeout SEC]
# 退出码: 0 符合预期；1 不符合；2 无法执行。
# 注意: REPRO_CMD 会以当前用户权限执行，只运行可信命令。

set -uo pipefail

expect="bug"
attempts="${ATTEMPTS:-5}"
outdir="${DEBUG_DIR:-}"
timeout_s=""

usage() {
    sed -n '2,7p' "$0" | sed 's/^# \{0,1\}//'
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --expect)
            [ "$#" -ge 2 ] || { echo "missing value for --expect" >&2; exit 2; }
            expect="$2"; shift 2 ;;
        --attempts)
            [ "$#" -ge 2 ] || { echo "missing value for --attempts" >&2; exit 2; }
            attempts="$2"; shift 2 ;;
        --outdir)
            [ "$#" -ge 2 ] || { echo "missing value for --outdir" >&2; exit 2; }
            outdir="$2"; shift 2 ;;
        --timeout)
            [ "$#" -ge 2 ] || { echo "missing value for --timeout" >&2; exit 2; }
            timeout_s="$2"; shift 2 ;;
        -h|--help)
            usage; exit 0 ;;
        *)
            echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

[ -n "${REPRO_CMD:-}" ] || { echo "REPRO_CMD is empty" >&2; exit 2; }
[ -n "${EXPECT_MARKER:-}" ] || { echo "EXPECT_MARKER is empty" >&2; exit 2; }
allow_nonzero="${ALLOW_NONZERO_EXIT:-0}"
case "$allow_nonzero" in 0|1) ;; *) echo "ALLOW_NONZERO_EXIT must be 0 or 1" >&2; exit 2 ;; esac
case "$expect" in bug|none) ;; *) echo "--expect must be bug or none" >&2; exit 2 ;; esac
case "$attempts" in ''|*[!0-9]*) echo "--attempts must be a positive integer" >&2; exit 2 ;; esac
[ "$attempts" -gt 0 ] || { echo "--attempts must be > 0" >&2; exit 2; }

if printf '' | grep -E -q -- "$EXPECT_MARKER" 2>/dev/null; then
    :
else
    grc=$?
    if [ "$grc" -eq 2 ]; then
        echo "EXPECT_MARKER is not a valid extended regex" >&2
        exit 2
    fi
fi

if [ -z "$outdir" ]; then
    outdir=".debug/repro-check-$(date +%Y%m%d-%H%M%S 2>/dev/null || date +%s)"
fi
mkdir -p "$outdir" 2>/dev/null || { echo "cannot create outdir: $outdir" >&2; exit 2; }

if [ -n "$timeout_s" ] && ! command -v timeout >/dev/null 2>&1; then
    echo "warning: timeout command not found; running without timeout" >&2
    timeout_s=""
fi

triggered=0
executed=0
unavailable=0
nonzero=0

for i in $(seq 1 "$attempts"); do
    log="$outdir/attempt-${i}.log"
    rcfile="$outdir/attempt-${i}.rc"
    if [ -n "$timeout_s" ]; then
        timeout "$timeout_s" bash -c "$REPRO_CMD" >"$log" 2>&1
        rc=$?
    else
        bash -c "$REPRO_CMD" >"$log" 2>&1
        rc=$?
    fi
    printf '%s\n' "$rc" > "$rcfile"

    if [ "$rc" -eq 127 ]; then
        unavailable=$((unavailable + 1))
        continue
    fi

    executed=$((executed + 1))
    if [ "$rc" -ne 0 ]; then
        nonzero=$((nonzero + 1))
    fi
    if grep -E -q -- "$EXPECT_MARKER" "$log"; then
        triggered=$((triggered + 1))
    fi
done

if [ "$executed" -eq 0 ]; then
    status="unavailable"
    exit_code=2
elif [ "$expect" = "bug" ]; then
    if [ "$triggered" -ge 1 ]; then status="pass"; exit_code=0; else status="fail"; exit_code=1; fi
else
    if [ "$triggered" -eq 0 ] && { [ "$nonzero" -eq 0 ] || [ "$allow_nonzero" -eq 1 ]; }; then
        status="pass"; exit_code=0
    else
        status="fail"; exit_code=1
    fi
fi

{
    echo "EXPECT=$expect"
    echo "ATTEMPTS=$attempts"
    echo "EXECUTED=$executed"
    echo "UNAVAILABLE=$unavailable"
    echo "NONZERO=$nonzero"
    echo "TRIGGERED=$triggered"
    echo "STATUS=$status"
    echo "EXIT=$exit_code"
} > "$outdir/result.env"

{
    echo "expect: $expect"
    echo "attempts: $attempts"
    echo "executed: $executed"
    echo "unavailable: $unavailable"
    echo "nonzero: $nonzero"
    echo "triggered: $triggered"
    echo "status: $status"
    echo "evidence: $outdir"
} > "$outdir/summary.txt"

cat "$outdir/summary.txt"
exit "$exit_code"
