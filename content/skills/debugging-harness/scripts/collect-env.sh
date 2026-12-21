#!/usr/bin/env bash
# 采集调试环境快照。只读取信息，不修改系统。
# 用法: collect-env.sh [--out FILE]
# 退出码: 0 成功；2 参数错误或无法写入。

set -uo pipefail

out=""

usage() {
    sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --out)
            [ "$#" -ge 2 ] || { echo "missing value for --out" >&2; exit 2; }
            out="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "unknown argument: $1" >&2
            exit 2
            ;;
    esac
done

if [ -n "$out" ]; then
    if [ -f "$(dirname "$0")/ensure-state-ignored.sh" ]; then
        bash "$(dirname "$0")/ensure-state-ignored.sh" "$out" >/dev/null 2>&1 || true
    fi
    mkdir -p "$(dirname "$out")" 2>/dev/null || { echo "cannot create dir for: $out" >&2; exit 2; }
    exec > "$out" 2>&1 || exit 2
fi

echo "collected_at: $(date -Is 2>/dev/null || date)"
echo "pwd: $PWD"

if command -v uname >/dev/null 2>&1; then
    echo "host: $(uname -srm 2>/dev/null)"
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "git_branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null)"
    echo "git_commit: $(git rev-parse HEAD 2>/dev/null)"
    echo "git_status:"
    GIT_OPTIONAL_LOCKS=0 git status --porcelain=v1 2>/dev/null | sed 's/^/  /'
else
    echo "git: not a repository"
fi

for tool in python3 node npm go rustc cargo gcc clang java dotnet; do
    if command -v "$tool" >/dev/null 2>&1; then
        version="$("$tool" --version 2>/dev/null | head -n 1)"
        printf '%s: %s\n' "$tool" "$version"
    fi
done

if command -v docker >/dev/null 2>&1; then
    echo "docker: $(docker --version 2>/dev/null)"
fi

echo "env_snapshot_done"
