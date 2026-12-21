#!/usr/bin/env python3
"""Validate walkthrough plan.md and progress.md against the repo state."""
import re
import sys
from pathlib import Path

REQUIRED_FIELDS = ("anchor", "what", "why", "question")
ALLOWED_STATUS = {
    "pending",
    "active",
    "reviewed",
    "commented",
    "change-requested",
    "skipped",
    "unreviewed",
}
FINAL_STATUS = {"reviewed", "commented", "change-requested", "skipped", "unreviewed"}
META_STATUS = {"planning", "walking", "done"}


def parse_plan(text):
    stops = []
    cur = None
    field = None
    for raw in text.splitlines():
        line = raw.rstrip()
        m = re.match(r"^###\s+S(\d+)\s*:\s*(.+?)\s*$", line)
        if m:
            if cur is not None:
                stops.append(cur)
            cur = {"num": int(m.group(1)), "title": m.group(2), "fields": {}}
            field = None
            continue
        if cur is None:
            continue
        fm = re.match(r"^- ([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if fm:
            field = fm.group(1).lower()
            cur["fields"][field] = fm.group(2).strip()
            continue
        if field and raw.startswith("  ") and line.strip():
            cur["fields"][field] = (cur["fields"][field] + " " + line.strip()).strip()
            continue
        if not line.strip():
            field = None
            continue
        field = None
    if cur is not None:
        stops.append(cur)
    return stops


def read_meta(path):
    meta = {}
    for raw in path.read_text(errors="replace").splitlines():
        if "=" in raw:
            k, v = raw.split("=", 1)
            meta[k.strip()] = v.strip()
    return meta


def line_count(path):
    return len(path.read_text(errors="replace").splitlines())


def resolve_state_dir(argv):
    if len(argv) != 2:
        print("usage: verify-plan.py <state-dir>", file=sys.stderr)
        return None
    state = Path(argv[1])
    if not state.is_absolute():
        state = Path.cwd() / state
    if not state.is_dir():
        print(f"error: state directory not found: {state}", file=sys.stderr)
        return None
    return state


def load_meta(state, errors):
    meta_path = state / "meta.txt"
    if not meta_path.exists():
        return None, f"missing {meta_path}"
    meta = read_meta(meta_path)
    status = meta.get("status", "")
    if status not in META_STATUS:
        errors.append(f"meta.txt status must be one of {sorted(META_STATUS)}: {status!r}")
    repo_root = Path(meta.get("repo_root", ""))
    if not meta.get("repo_root") or not repo_root.is_dir():
        return None, f"meta.txt repo_root is not a directory: {repo_root}"
    return (status, repo_root), None


def check_plan_layout(stops, errors, warnings):
    if not stops:
        errors.append("plan.md has no stops (expected headings like '### S1: <title>')")
    if len(stops) > 10:
        errors.append(f"too many stops: {len(stops)} (max 10; split or prioritize)")
    elif len(stops) > 6:
        warnings.append(f"{len(stops)} stops is long; consider splitting the tour")
    nums = [s["num"] for s in stops]
    if nums != list(range(1, len(stops) + 1)):
        errors.append(f"stop ids must be sequential S1..S{len(stops)} in order: got {nums}")


def load_plan(state, errors, warnings):
    plan_path = state / "plan.md"
    if not plan_path.exists():
        return None, f"missing {plan_path}"
    stops = parse_plan(plan_path.read_text(errors="replace"))
    check_plan_layout(stops, errors, warnings)
    return stops, None


def load_changed_files(state, warnings):
    changed_path = state / "changed-files.txt"
    if not changed_path.exists():
        warnings.append("changed-files.txt missing; anchor scope check skipped")
        return set()
    changed = set()
    for raw in changed_path.read_text(errors="replace").splitlines():
        p = raw.strip()
        if p.startswith("./"):
            p = p[2:]
        if p:
            changed.add(p)
    return changed


def check_anchor(label, anchor, repo_root, changed, errors):
    m = re.match(r"^(.+):(\d+)$", anchor)
    if not m:
        errors.append(f"{label}: anchor must be path:line: {anchor!r}")
        return
    rel, line_s = m.group(1), m.group(2)
    if rel.startswith("/"):
        errors.append(f"{label}: anchor must be repo-relative: {anchor}")
        return
    line = int(line_s)
    if line < 1:
        errors.append(f"{label}: anchor line must be >= 1: {anchor}")
        return
    if changed and rel not in changed:
        errors.append(f"{label}: anchor file not in changed-files.txt: {rel}")
        return
    target = repo_root / rel
    if not target.is_file():
        errors.append(f"{label}: anchor file not found: {rel}")
        return
    total = line_count(target)
    if line > total:
        errors.append(f"{label}: anchor line {line} out of range 1-{total}: {rel}")


def check_stop(stop, repo_root, changed, errors, warnings):
    label = f"S{stop['num']}"
    fields = stop["fields"]
    extra = sorted(set(fields) - set(REQUIRED_FIELDS))
    if extra:
        warnings.append(f"{label}: unknown fields ignored: {', '.join(extra)}")
    missing = [k for k in REQUIRED_FIELDS if not fields.get(k, "").strip()]
    if missing:
        errors.append(f"{label}: missing or empty fields: {', '.join(missing)}")
    anchor = fields.get("anchor", "").strip()
    if anchor:
        check_anchor(label, anchor, repo_root, changed, errors)


def parse_progress(text, nums, errors):
    entries = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        cm = re.match(r"^current:\s*(.+?)\s*$", line)
        if cm:
            current = cm.group(1)
            continue
        em = re.match(r"^- S(\d+):\s*([a-z][a-z-]*)\s*(?:(?:—|–|-)\s*(.*))?$", line)
        if em:
            num = int(em.group(1))
            st = em.group(2)
            if num in entries:
                errors.append(f"progress.md: duplicate entry for S{num}")
            elif num not in nums:
                errors.append(f"progress.md: unknown stop S{num}")
            else:
                if st not in ALLOWED_STATUS:
                    errors.append(
                        f"progress.md: invalid status for S{num}: {st!r} "
                        f"(allowed: {', '.join(sorted(ALLOWED_STATUS))})"
                    )
                entries[num] = st
            continue
        if line and not line.startswith("#"):
            errors.append(f"progress.md: unparseable line: {line!r}")
    return current, entries


def check_current(current, nums, errors):
    if current is None:
        errors.append("progress.md: missing 'current:' line")
        return
    if current == "done":
        return
    m = re.match(r"^S(\d+)$", current)
    if not m:
        errors.append("progress.md: current must be S<n> or done")
    elif int(m.group(1)) not in nums:
        errors.append(f"progress.md: current references unknown stop S{m.group(1)}")


def check_final_statuses(current, entries, nums, errors):
    if current not in (None, "done"):
        errors.append("meta status=done but progress.md current is not done")
    for n in nums:
        if entries.get(n) not in FINAL_STATUS:
            errors.append(f"progress.md: S{n} needs a final status before wrap-up")


def check_progress(state, status, nums, errors):
    progress_path = state / "progress.md"
    if not progress_path.exists():
        if status == "done":
            errors.append("meta status=done but progress.md is missing")
        return
    current, entries = parse_progress(
        progress_path.read_text(errors="replace"), nums, errors
    )
    check_current(current, nums, errors)
    if status == "done":
        check_final_statuses(current, entries, nums, errors)


def check_summary(state, status, errors):
    if status != "done":
        return
    summary_path = state / "summary.md"
    if not summary_path.exists() or not summary_path.read_text(errors="replace").strip():
        errors.append("meta status=done but summary.md is missing or empty")


def check_state(state, errors, warnings):
    meta, fatal = load_meta(state, errors)
    if fatal:
        return None, fatal
    status, repo_root = meta
    stops, fatal = load_plan(state, errors, warnings)
    if fatal:
        return None, fatal
    nums = [s["num"] for s in stops]
    changed = load_changed_files(state, warnings)
    for stop in stops:
        check_stop(stop, repo_root, changed, errors, warnings)
    check_progress(state, status, nums, errors)
    check_summary(state, status, errors)
    return stops, None


def report(warnings, errors, stop_count):
    for w in warnings:
        print(f"warn: {w}")
    if errors:
        for e in errors:
            print(f"FAIL: {e}")
        return 1
    print(f"PASS: {stop_count} stops, anchors valid")
    return 0


def main():
    state = resolve_state_dir(sys.argv)
    if state is None:
        return 2
    errors = []
    warnings = []
    stops, fatal = check_state(state, errors, warnings)
    if fatal:
        print(f"FAIL: {fatal}")
        return 1
    return report(warnings, errors, len(stops))


if __name__ == "__main__":
    sys.exit(main())
