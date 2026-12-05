#!/usr/bin/env python3
"""Cognitive Tours map + repo -> ROFL facts, for the skills of plugin 0.3.0.

usage: scan.py MAP.json REPO [SINCE] > map.rofl

MAP.json is a map as the site's /api/data serves it (or a backups/*.json).
REPO is a checkout of the code it describes. SINCE (YYYY-MM-DD) bounds the git
history read; without it, the date of the newest backups/backup-*.json, as the
audit skills choose it.

Lookup only: what the map says, which files exist, what git says about them,
each ADR's Status line. The rules in cognitive-tours.rofl decide what is wrong.
Dates are numbers YYYYMMDD so that rules can compare them.
"""
import json, os, re, subprocess, sys

def q(s):
    return json.dumps(s if s is not None else "", ensure_ascii=False)

def day(iso):
    return int(iso[:10].replace("-", "")) if iso else 0

def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, check=True).stdout

def stem(label):
    w = (label.split() or [""])[0]
    for suf in ("ed", "es", "s"):
        if w.endswith(suf) and not w.endswith("ss") and len(w) > len(suf) + 3:
            return w[: -len(suf)]
    return w

SKIP = [(r"^\.github/", "ci"),
        (r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Cargo\.lock)$", "lockfile"),
        (r"(^|/)generated/|\.generated\.", "generated"),
        (r"^backups/", "backup"),
        (r"^(?!docs/adr/).*\.md$", "doc"),
        (r"^(?!.*\.(tsx?|jsx?|mjs|cjs|py|prisma|sql|sh)$)(?!docs/adr/)", "not_code")]

def main(map_file, repo, since=None):
    d = json.load(open(map_file))
    if not since:
        b = sorted(f for f in os.listdir(os.path.join(repo, "backups")) if re.match(r"backup-\d{4}-\d\d-\d\d", f))
        since = b[-1][7:17]
    out = [f"-- {os.path.basename(map_file)}, repo at {git(repo, 'rev-parse', '--short', 'HEAD').strip()}, since {since}",
           f"since({day(since)})."]
    gone = {}
    for w in d["waypoints"]:
        wid = q(w["id"])
        out += [f"waypoint({wid}, {q(w['label'])}).", f"wtype({wid}, {q(w['type'])})."]
        fp = (w.get("filePath") or "").strip().removeprefix("./")
        if fp.startswith(("http://", "https://")):
            out.append(f"external({wid}, {q(fp)}).")
        elif fp:
            out.append(f"anchored({wid}, {q(fp)}).")
            if os.path.exists(os.path.join(repo, fp)):
                out.append(f"file_exists({q(fp)}).")
            else:
                gone[fp] = 1
        out.append(f"described({wid}, {q(w.get('description'))}).")
        pos = w.get("position") or {}
        if "x" in pos:
            out.append(f"at({wid}, {round(pos['x'])}, {round(pos['y'])}).")
        text = ((w.get("description") or "") + " " + (w.get("notes") or "")).lower()
        if "drafted by claude" in text or "written by claude" in text:
            out.append(f"drafted({wid}).")
        if re.search(r"\b(superseded|reversed|replaced by)\b", text):
            out.append(f"says_replaced({wid}).")
        if w["label"].strip().lower().startswith("(deferred)"):
            out.append(f"map_status({wid}, deferred).")
    for fp in gone:
        h = git(repo, "log", "--diff-filter=DR", "-1", "--format=%h%x09%ad%x09%s", "--date=short", "--", fp).strip()
        if h:
            hh, dd, ss = h.split("\t", 2)
            out.append(f"gone_in({q(fp)}, {q(hh)}, {day(dd)}, {q(ss)}).")
            r = git(repo, "log", "--diff-filter=R", "-1", "-M", "--name-status", "--format=", "--", fp).split()
            if len(r) >= 3:
                out.append(f"renamed_to({q(fp)}, {q(r[2])}).")
    labels = set()
    for e in d["edges"]:
        lab = (e.get("label") or "").strip()
        labels.add(lab)
        out.append(f"edge({q(e['source'])}, {q(lab)}, {q(e['target'])}).")
    for k, lab in enumerate(sorted(labels)):
        out.append(f"label_stem({q(lab)}, {q(stem(lab))}, {k}).")
    names = {w["id"]: w["label"] for w in d["waypoints"]}
    for t in d["tours"]:
        tid = q(t["id"])
        out += [f"tour({tid}, {q(t['name'])}).", f"tour_updated({tid}, {day(t.get('updatedAt'))})."]
        for i, s in enumerate(t["stops"], 1):
            out.append(f"stop({tid}, {i}, {q(s['waypointId'])}).")
            n = (s.get("narrative") or "").lower()
            if n.strip():
                out.append(f"narrative({tid}, {i}).")
                out.append(f"bridge_text({tid}, {i}, {q(s['narrative'].strip())}).")
            for wid, lab in names.items():
                if wid != s["waypointId"] and len(lab.split()) > 1 and lab.lower() in n:
                    out.append(f"bridge_mentions({tid}, {i}, {q(wid)}).")
    adr = os.path.join(repo, "docs", "adr")
    if os.path.isdir(adr):
        for f in sorted(os.listdir(adr)):
            m = re.search(r"^\*\*Status:?\*\*:?\s*(\w+)", open(os.path.join(adr, f)).read(), re.M)
            if m:
                out.append(f"adr_doc({q('docs/adr/' + f)}, {m.group(1).lower()}).")
    commit = None
    seen = set()
    for line in git(repo, "log", f"--since={since} 00:00", "--name-only", "--format=@%h%x09%ad%x09%s", "--date=short").splitlines():
        if line.startswith("@"):
            commit = line[1:].split("\t", 2)
        elif line and os.path.exists(os.path.join(repo, line)):
            f = line
            if f not in seen:
                seen.add(f)
                out.append(f"changed_since({q(f)}).")
                out.append(f"last_changed({q(f)}, {day(commit[1])}).")
                for pat, why in SKIP:
                    if re.search(pat, f):
                        out.append(f"skipped({q(f)}, {why}).")
                        break
            out.append(f"touched({q(f)}, {q(commit[0])}, {day(commit[1])}, {q(commit[2])}).")
    print("\n".join(out))

if __name__ == "__main__":
    main(*sys.argv[1:4])
