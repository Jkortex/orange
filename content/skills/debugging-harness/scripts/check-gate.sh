#!/usr/bin/env bash
# 检查某一门禁的产物是否齐全。
# 用法: check-gate.sh <G0|G1|G2|G3|G4|G5> <debug-dir>
# 退出码: 0 齐全；1 有缺失；2 参数错误或目录不存在。

set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
gate="${1:-}"
dir="${2:-}"

case "$gate" in
    G0|G1|G2|G3|G4|G5) ;;
    *)
        echo "usage: check-gate.sh <G0|G1|G2|G3|G4|G5> <debug-dir>" >&2
        exit 2
        ;;
esac

if [ -z "$dir" ] || [ ! -d "$dir" ]; then
    echo "debug dir not found: ${dir:-<empty>}" >&2
    exit 2
fi

if [ -f "$SCRIPT_DIR/ensure-state-ignored.sh" ]; then
    bash "$SCRIPT_DIR/ensure-state-ignored.sh" "$dir" >/dev/null 2>&1 || true
fi

fail=0

need_file() {
    local file="$dir/$1"
    if [ -s "$file" ]; then
        echo "OK: $1"
    else
        echo "MISSING: $1 (不存在或为空)"
        fail=1
    fi
}

reject_placeholders() {
    local rel="$1"
    local file="$dir/$rel"
    [ -s "$file" ] || return
    if grep -E -q '^[[:space:]]*([-*+]|[0-9]+\.)?[[:space:]]*[^:：]+[:：][[:space:]]*<[^>]+>[[:space:]]*$' "$file" \
        || grep -E -q '^[[:space:]]*<[^>]+>[[:space:]]*$' "$file"; then
        echo "MISSING: $rel 仍含未填写的 <...> 占位符"
        fail=1
    fi
}

need_label_content() {
    local rel="$1" pattern="$2" label="$3"
    local file="$dir/$rel"
    if [ ! -s "$file" ]; then
        echo "MISSING: $rel (不存在或为空)"
        fail=1
        return
    fi
    if awk -v pat="$pattern" '
        function trim(s) {
            sub(/^[[:space:]]+/, "", s)
            sub(/[[:space:]]+$/, "", s)
            return s
        }
        function strip_markers(s) {
            s = trim(s)
            sub(/^[-*+][[:space:]]+/, "", s)
            sub(/^\[[ xX]\][[:space:]]+/, "", s)
            sub(/^[0-9]+\.[[:space:]]+/, "", s)
            return trim(s)
        }
        function value_of(s,    c, a) {
            c = index(s, "：")
            a = index(s, ":")
            if (c > 0 && (a == 0 || c < a)) return trim(substr(s, c + 1))
            if (a > 0) return trim(substr(s, a + 1))
            return s
        }
        function real_value(v,    low) {
            v = trim(v)
            if (v == "") return 0
            if (v ~ /^<.*>$/) return 0
            low = tolower(v)
            if (low == "todo" || low == "tbd" || v == "...") return 0
            return 1
        }
        BEGIN { lowpat = tolower(pat); ok = 0; pending = 0; ignored = 0; in_fence = 0 }
        {
            line = $0
            if (line ~ /^[[:space:]]*(```|~~~)/) { in_fence = !in_fence; next }
            if (!in_fence && line ~ /^[[:space:]]*#+[[:space:]]+/) {
                h = line
                sub(/^[[:space:]]*#+[[:space:]]+/, "", h)
                lowh = tolower(h)
                if (lowh ~ /(示例|example|检查清单|checklist)/) {
                    ignored = 1
                    pending = 0
                    next
                }
                ignored = 0
                pending = (lowh ~ "^(" lowpat ")([[:space:]]|$|[：:（(])") ? 1 : 0
                next
            }
            if (ignored) next
            if (line !~ /^[[:space:]]*[-*+][[:space:]]*\[[ xX]\]/) {
                s = trim(line)
                sub(/^[-*+][[:space:]]+/, "", s)
                sub(/^[*_`]+/, "", s)
                low = tolower(s)
                if (match(low, "^(" lowpat ")[*_`]*[[:space:]]*[:：]")) {
                    if (real_value(substr(s, RLENGTH + 1))) { ok = 1; exit }
                    next
                }
            }
            if (pending) {
                if (trim(line) == "") next
                s = strip_markers(line)
                if (real_value(value_of(s))) { ok = 1; exit }
            }
        }
        END { exit ok ? 0 : 1 }
    ' "$file"; then
        echo "OK: $rel 含${label}"
    else
        echo "MISSING: $rel 缺少有效的${label}"
        fail=1
    fi
}

section_has_entry() {
    local rel="$1" pattern="$2" min_cells="$3" label="$4"
    local file="$dir/$rel"
    if [ ! -s "$file" ]; then
        echo "MISSING: $rel (不存在或为空)"
        fail=1
        return
    fi
    if awk -v pat="$pattern" -v mincells="$min_cells" '
        function trim(s) {
            sub(/^[[:space:]]+/, "", s)
            sub(/[[:space:]]+$/, "", s)
            return s
        }
        function real_cell(v,    low) {
            v = trim(v)
            if (v == "") return 0
            if (v ~ /^<.*>$/) return 0
            low = tolower(v)
            if (low == "todo" || low == "tbd" || v == "...") return 0
            return 1
        }
        function is_sep(s,    t) {
            t = s
            gsub(/[|: \t-]/, "", t)
            return (t == "" && s ~ /-/)
        }
        { lines[NR] = $0 }
        END {
            lowpat = tolower(pat)
            in_sec = 0
            found = 0
            for (i = 1; i <= NR; i++) {
                line = lines[i]
                if (line ~ /^[[:space:]]*#+[[:space:]]+/) {
                    h = line
                    sub(/^[[:space:]]*#+[[:space:]]+/, "", h)
                    if (tolower(h) ~ "(" lowpat ")") {
                        in_sec = 1
                        found = 1
                        sec[i] = 1
                        continue
                    }
                    in_sec = 0
                }
                if (in_sec) sec[i] = 1
            }
            ok = 0
            for (i = 1; i <= NR; i++) {
                if (found && !sec[i]) continue
                line = lines[i]
                if (line ~ /^[[:space:]]*\|/) {
                    if (is_sep(line)) continue
                    if (i < NR && lines[i+1] ~ /^[[:space:]]*\|/ && is_sep(lines[i+1])) continue
                    n = split(line, cells, "|")
                    cnt = 0
                    for (k = 1; k <= n; k++) {
                        if (real_cell(trim(cells[k]))) cnt++
                    }
                    if (cnt >= mincells) { ok = 1; break }
                } else if (line ~ /^[[:space:]]*([-*+]|[0-9]+\.)[[:space:]]+/) {
                    s = line
                    sub(/^[[:space:]]+/, "", s)
                    sub(/^[-*+][[:space:]]+/, "", s)
                    sub(/^\[[ xX]\][[:space:]]+/, "", s)
                    sub(/^[0-9]+\.[[:space:]]+/, "", s)
                    s = trim(s)
                    if (s == "") continue
                    c = index(s, "：")
                    a = index(s, ":")
                    if (c > 0 && (a == 0 || c < a)) val = trim(substr(s, c + 1))
                    else if (a > 0) val = trim(substr(s, a + 1))
                    else val = s
                    if (real_cell(val)) { ok = 1; break }
                }
            }
            exit ok ? 0 : 1
        }
    ' "$file"; then
        echo "OK: $rel 含已填写的${label}"
    else
        echo "MISSING: $rel 缺少已填写的${label}"
        fail=1
    fi
}

section_has_status() {
    local rel="$1" pattern="$2" label="$3"
    local file="$dir/$rel"
    if [ ! -s "$file" ]; then
        echo "MISSING: $rel (不存在或为空)"
        fail=1
        return
    fi
    if awk -v pat="$pattern" '
        function trim(s) {
            sub(/^[[:space:]]+/, "", s)
            sub(/[[:space:]]+$/, "", s)
            return s
        }
        function clean_cell(s) {
            s = trim(s)
            gsub(/[*_`]/, "", s)
            return trim(s)
        }
        function real_cell(v,    low) {
            v = trim(v)
            if (v == "") return 0
            if (v ~ /^<.*>$/) return 0
            low = tolower(v)
            if (low == "todo" || low == "tbd" || v == "...") return 0
            return 1
        }
        function is_status(s,    low) {
            low = tolower(clean_cell(s))
            return (low == "确认" || low == "排除" || low == "待定" || low == "confirmed" || low == "excluded" || low == "pending")
        }
        function is_sep(s,    t) {
            t = s
            gsub(/[|: \t-]/, "", t)
            return (t == "" && s ~ /-/)
        }
        { lines[NR] = $0 }
        END {
            lowpat = tolower(pat)
            in_sec = 0
            found = 0
            for (i = 1; i <= NR; i++) {
                line = lines[i]
                if (line ~ /^[[:space:]]*#+[[:space:]]+/) {
                    h = line
                    sub(/^[[:space:]]*#+[[:space:]]+/, "", h)
                    if (tolower(h) ~ "(" lowpat ")") {
                        in_sec = 1
                        found = 1
                        sec[i] = 1
                        continue
                    }
                    in_sec = 0
                }
                if (in_sec) sec[i] = 1
            }
            ok = 0
            status_col = 0
            for (i = 1; i <= NR; i++) {
                if (found && !sec[i]) continue
                line = lines[i]
                if (line ~ /^[[:space:]]*\|/) {
                    if (is_sep(line)) continue
                    n = split(line, cells, "|")
                    if (i < NR && lines[i+1] ~ /^[[:space:]]*\|/ && is_sep(lines[i+1])) {
                        status_col = 0
                        for (k = 1; k <= n; k++) {
                            if (tolower(clean_cell(cells[k])) ~ /(状态|status)/) status_col = k
                        }
                        continue
                    }
                    cnt = 0
                    for (k = 1; k <= n; k++) {
                        if (real_cell(trim(cells[k]))) cnt++
                    }
                    if (cnt < 3) continue
                    if (status_col > 0 && status_col <= n) {
                        if (is_status(cells[status_col])) { ok = 1; break }
                    } else {
                        for (k = 1; k <= n; k++) {
                            if (is_status(cells[k])) { ok = 1; break }
                        }
                        if (ok) break
                    }
                } else if (line ~ /^[[:space:]]*[-*+][[:space:]]+/) {
                    low = tolower(line)
                    if (low ~ /(状态|status)[[:space:]]*[:：][[:space:]]*(确认|排除|待定|confirmed|excluded|pending)([^a-z]|$)/) {
                        pre = line
                        sub(/(状态|status)[[:space:]]*[:：].*$/, "", pre)
                        sub(/^[-*+][[:space:]]+/, "", pre)
                        sub(/^\[[ xX]\][[:space:]]+/, "", pre)
                        if (real_cell(trim(pre))) { ok = 1; break }
                    }
                }
            }
            exit ok ? 0 : 1
        }
    ' "$file"; then
        echo "OK: $rel 含已填写的${label}"
    else
        echo "MISSING: $rel 缺少已填写的${label}"
        fail=1
    fi
}

need_trigger_rate() {
    local rel="$1"
    local file="$dir/$rel"
    if [ ! -s "$file" ]; then
        echo "MISSING: $rel (不存在或为空)"
        fail=1
        return
    fi
    if awk '
        function trim(s) {
            sub(/^[[:space:]]+/, "", s)
            sub(/[[:space:]]+$/, "", s)
            return s
        }
        function real_value(v,    low) {
            v = trim(v)
            if (v == "") return 0
            if (v ~ /^<.*>$/) return 0
            low = tolower(v)
            if (low == "todo" || low == "tbd" || v == "...") return 0
            return 1
        }
        BEGIN { ok = 0; ignored = 0 }
        {
            line = $0
            if (line ~ /^[[:space:]]*#+[[:space:]]+/) {
                h = line
                sub(/^[[:space:]]*#+[[:space:]]+/, "", h)
                ignored = (tolower(h) ~ /(示例|example|检查清单|checklist)/) ? 1 : 0
                next
            }
            if (ignored) next
            tmp = line
            gsub(/<[^>]*>/, "", tmp)
            if (tmp ~ /[0-9]+[[:space:]]*\/[[:space:]]*[0-9]+/) { ok = 1; exit }
            s = trim(line)
            sub(/^[-*+][[:space:]]+/, "", s)
            low = tolower(s)
            if (match(low, "^(触发率|trigger[._ ]?rate)[*_`]*[[:space:]]*[:：]")) {
                if (real_value(substr(s, RLENGTH + 1))) { ok = 1; exit }
            }
            if (match(low, "^(成功/尝试|成功|success/attempt|success|attempts?)[*_`]*[[:space:]]*[:：]")) {
                if (real_value(substr(s, RLENGTH + 1))) { ok = 1; exit }
            }
        }
        END { exit ok ? 0 : 1 }
    ' "$file"; then
        echo "OK: $rel 含触发率"
    else
        echo "MISSING: $rel 缺少有效的触发率"
        fail=1
    fi
}

need_env_var() {
    local rel="$1" var="$2"
    local file="$dir/$rel"
    local line val
    if [ ! -s "$file" ]; then
        echo "MISSING: $rel (不存在或为空)"
        fail=1
        return
    fi
    line="$(grep -E "^[[:space:]]*(export[[:space:]]+)?${var}=" "$file" | tail -n 1)"
    if [ -z "$line" ]; then
        echo "MISSING: $rel 缺少 ${var}"
        fail=1
        return
    fi
    val="${line#*=}"
    val="$(printf '%s' "$val" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    case "$val" in
        \'*\') val="${val#\'}"; val="${val%\'}" ;;
        \"*\") val="${val#\"}"; val="${val%\"}" ;;
    esac
    val="$(printf '%s' "$val" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
    if [ -z "$val" ] || [ "$val" = "..." ] || [ "$val" = "TODO" ] || [ "$val" = "TBD" ] || [[ "$val" =~ ^\<.*\>$ ]]; then
        echo "MISSING: $rel 的 ${var} 为空或仍是占位符"
        fail=1
    else
        echo "OK: $rel 含 ${var}"
    fi
}

case "$gate" in
    G0)
        need_file problem.md
        reject_placeholders problem.md
        need_label_content problem.md "预期行为|预期|expected" "预期"
        need_label_content problem.md "实际症状|实际观察|实际|actual" "实际"
        need_label_content problem.md "影响范围|影响|impact" "影响"
        need_label_content problem.md "已排除项|已排除|excluded" "已排除"
        ;;
    G1)
        need_file repro-check.md
        need_file env.txt
        reject_placeholders repro-check.md
        need_label_content repro-check.md "预期|expected" "预期"
        need_label_content repro-check.md "实际观察|观察方式|观察|observed|observation" "观察方式"
        need_trigger_rate repro-check.md
        need_env_var repro-check.md REPRO_CMD
        need_env_var repro-check.md EXPECT_MARKER
        ;;
    G2)
        need_file entrypoints.md
        reject_placeholders entrypoints.md
        section_has_entry entrypoints.md "入口|entry|candidate" 2 "候选入口"
        section_has_entry entrypoints.md "排除|exclud" 2 "排除清单"
        ;;
    G3)
        need_file hypotheses.md
        reject_placeholders hypotheses.md
        section_has_status hypotheses.md "假设|hypoth" "假设台账状态"
        need_file root-cause.md
        reject_placeholders root-cause.md
        need_label_content root-cause.md "根因陈述|根因|root.cause" "根因陈述"
        ;;
    G4)
        need_file fix-plan.md
        reject_placeholders fix-plan.md
        need_label_content fix-plan.md "根因陈述|根因|root.cause" "根因"
        need_label_content fix-plan.md "回滚|rollback" "回滚"
        need_label_content fix-plan.md "副作用检查|副作用|side.effect" "副作用"
        ;;
    G5)
        need_file verification.md
        reject_placeholders verification.md
        need_label_content verification.md "baseline|基线" "baseline"
        need_label_content verification.md "fixed|修复后" "fixed"
        need_label_content verification.md "rollback|回滚|撤销" "rollback"
        need_label_content verification.md "independent|独立" "independent"
        ;;
esac

if [ "$fail" -eq 0 ]; then
    echo "GATE $gate: PASS"
    exit 0
else
    echo "GATE $gate: FAIL"
    exit 1
fi
