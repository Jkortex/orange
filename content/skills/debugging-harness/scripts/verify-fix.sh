#!/usr/bin/env bash
# 四段修复验证：baseline -> fixed -> rollback -> check。
# 环境变量: REPRO_CMD(必填), EXPECT_MARKER(必填), ATTEMPTS(默认5), DEBUG_DIR
# 用法: verify-fix.sh <baseline|fixed|rollback|check> [--outdir DIR] [--allow-missing-rollback]
# 退出码: 0 通过；1 失败；2 无法执行。

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
phase="${1:-}"
if [ "$#" -gt 0 ]; then shift; fi

outdir=""
allow_missing_rollback=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --outdir)
            [ "$#" -ge 2 ] || { echo "missing value for --outdir" >&2; exit 2; }
            outdir="$2"; shift 2 ;;
        --allow-missing-rollback)
            allow_missing_rollback=1; shift ;;
        -h|--help)
            sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'
            exit 0 ;;
        *)
            echo "unknown argument: $1" >&2; exit 2 ;;
    esac
done

case "$phase" in
    baseline|fixed|rollback|check) ;;
    *)
        echo "usage: verify-fix.sh <baseline|fixed|rollback|check> [--outdir DIR]" >&2
        exit 2 ;;
esac

if [ -z "$outdir" ]; then
    outdir="${DEBUG_DIR:-.debug}/verify-fix"
fi

get_val() {
    sed -n "s/^$2=//p" "$1" 2>/dev/null | head -n 1
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

run_phase() {
    local name="$1" expect="$2" invalid_code="$3"
    echo "== phase: $name (expect: $expect) =="
    bash "$SCRIPT_DIR/run-repro-check.sh" --expect "$expect" --outdir "$outdir/$name"
    local rc=$?
    if [ "$rc" -eq 2 ]; then
        echo "phase $name: UNAVAILABLE" >&2
        exit 2
    fi
    if [ "$rc" -eq 1 ] && [ "$invalid_code" -eq 2 ]; then
        echo "phase $name: 预期未满足，无法继续验证" >&2
        exit 2
    fi
    exit "$rc"
}

case "$phase" in
    baseline)
        run_phase baseline bug 2
        ;;
    fixed)
        run_phase fixed none 1
        ;;
    rollback)
        run_phase rollback bug 1
        ;;
    check)
        base="$outdir/baseline/result.env"
        fix="$outdir/fixed/result.env"
        roll="$outdir/rollback/result.env"

        if [ ! -f "$base" ] || [ ! -f "$fix" ]; then
            echo "missing baseline or fixed result under: $outdir" >&2
            exit 2
        fi

        b_status="$(get_val "$base" STATUS)"
        f_status="$(get_val "$fix" STATUS)"
        b_trig="$(get_val "$base" TRIGGERED)"
        f_trig="$(get_val "$fix" TRIGGERED)"

        if [ -z "$b_trig" ] || [ -z "$f_trig" ] || [ -z "$b_status" ] || [ -z "$f_status" ]; then
            echo "cannot read STATUS/TRIGGERED from baseline or fixed result.env" >&2
            exit 2
        fi
        if ! is_uint "$b_trig" || ! is_uint "$f_trig"; then
            echo "invalid TRIGGERED value in baseline or fixed result.env" >&2
            exit 2
        fi

        r_trig=""
        r_status=""
        if [ -f "$roll" ]; then
            r_trig="$(get_val "$roll" TRIGGERED)"
            r_status="$(get_val "$roll" STATUS)"
            if [ -z "$r_trig" ] || [ -z "$r_status" ]; then
                echo "cannot read STATUS/TRIGGERED from rollback result.env: $roll" >&2
                exit 2
            fi
            if ! is_uint "$r_trig"; then
                echo "invalid TRIGGERED value in rollback result.env: $roll" >&2
                exit 2
            fi
        elif [ "$allow_missing_rollback" -eq 1 ]; then
            r_status="skipped"
        else
            echo "missing rollback result under: $outdir (use --allow-missing-rollback only with a recorded reason)" >&2
            exit 2
        fi

        echo "phase      status    triggered"
        echo "baseline   ${b_status:-?}       $b_trig"
        echo "fixed      ${f_status:-?}       $f_trig"
        if [ -n "$r_trig" ]; then
            echo "rollback   ${r_status:-?}       $r_trig"
        else
            echo "rollback   (skipped: allowed)"
        fi

        if [ "$b_status" = "pass" ] && [ "$f_status" = "pass" ] \
            && [ "$b_trig" -gt 0 ] && [ "$f_trig" -eq 0 ] \
            && { [ -z "$r_trig" ] || { [ "$r_status" = "pass" ] && [ "$r_trig" -gt 0 ]; }; }; then
            echo "verify: PASS"
            exit 0
        fi
        echo "verify: FAIL"
        exit 1
        ;;
esac
