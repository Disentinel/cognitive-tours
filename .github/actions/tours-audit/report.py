#!/usr/bin/env python3
"""Ask the audit rules and write the findings as Markdown.

usage: report.py MAP.json FACTS.rofl RULES.rofl [--fail-on KIND,...] > report.md

Each section is one relation of cognitive-tours.rofl asked through `rofl ask
--json`; ids are shown with the labels the map gives them. Exit 1 if a relation
named in --fail-on has a row, else 0. Nothing is written anywhere but stdout.
"""
import json, subprocess, sys

SECTIONS = [
    ("dead_anchor_gone[audit](W, F, H, S)", "Waypoint points at a deleted file", "audit-waypoints", ["W", "F", "H", "S"]),
    ("dead_anchor_moved[audit](W, F, New)", "Waypoint points at a renamed file", "audit-waypoints", ["W", "F", "New"]),
    ("never_in_repo[audit](W, F)", "Waypoint points at a file git never had", "audit-waypoints", ["W", "F"]),
    ("no_waypoint[audit](F)", "Changed since the date, no waypoint", "audit-tours A", ["F"]),
    ("in_no_tour[audit](F)", "Changed since the date, waypoint in no tour", "audit-tours A", ["F"]),
    ("missing_stop[audit](T, N, W)", "Consider a stop (linked to stop N and N+1, in no tour)", "audit-tours B", ["T", "N", "W"]),
    ("wrong_place[audit](T, N, W)", "Bridge names a waypoint that is not in the tour", "audit-tours B", ["T", "N", "W"]),
    ("silent_stop[audit](T, N)", "Stop with no bridge to the next", "audit-tours B", ["T", "N"]),
    ("redundant_edge[audit](A, L, B)", "Edge implied by a longer path of the same label", "audit-tours B", ["A", "L", "B"]),
    ("bridge_older[audit](T, N, F)", "Stop's file changed after the tour was saved (bridge may be stale)", "audit-tours B", ["T", "N", "F"]),
    ("external_link[audit](W, U)", "External, not checked", "audit-tours C", ["W", "U"]),
    ("same_stem[audit](A, B)", "Edge labels of one stem", "audit-tours D", ["A", "B"]),
    ("reversed[audit](L, V, A, B)", "Label whose ends are a vocabulary label's, reversed", "audit-tours D", ["L", "V", "A", "B"]),
    ("intent_to_judge[audit](I, F)", "Changed file under a stated intent (judge: drift or out of date?)", "audit-intent", ["I", "F"]),
    ("adr_status_drift[audit](W, F, D, M)", "ADR status differs between doc and map", "ADRs", ["W", "F", "D", "M"]),
    ("adr_unmapped[audit](F)", "Accepted ADR with no waypoint", "ADRs", ["F"]),
    ("unverified[audit](W)", "Drafted by Claude, not yet rewritten", "provenance", ["W"]),
    ("orphan[audit](W)", "Waypoint with no edge and in no tour", "map", ["W"]),
]

def main(map_file, facts, rules, *opts):
    fail_on = set()
    if "--fail-on" in opts:
        fail_on = {k.strip() for k in opts[opts.index("--fail-on") + 1].split(",") if k.strip()}
    d = json.load(open(map_file))
    names = {w["id"]: f'{w["label"]} ({w["type"]})' for w in d["waypoints"]}
    names.update({t["id"]: t["name"] for t in d["tours"]})
    show = lambda v: names.get(v, v)
    out, failed, total = [], [], 0
    for q, title, skill, cols in SECTIONS:
        r = subprocess.run(["rofl", "ask", "--json", q, facts, rules], capture_output=True, text=True)
        if r.returncode not in (0, 5):
            sys.exit(f"rofl ask {q}: exit {r.returncode}\n{r.stderr}")
        res = json.loads(r.stdout)
        idx = [res["vars"].index(c) for c in cols]
        rows = [[show(json.loads(row[i]) if row[i].startswith('"') else row[i]) for i in idx] for row in res["rows"]]
        if not rows:
            continue
        total += len(rows)
        kind = q.split("[")[0]
        if kind in fail_on:
            failed.append(kind)
        out.append(f"### {title} · {len(rows)}\n\n<sub>{skill} · `{kind}`</sub>\n")
        out.append("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
        out += ["| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |" for row in sorted(rows)[:50]]
        if len(rows) > 50:
            out.append(f"\n… and {len(rows) - 50} more")
        out.append("")
    head = [f"## Cognitive Tours audit: {total} findings",
            f"{len(d['waypoints'])} waypoints, {len(d['edges'])} edges, {len(d['tours'])} tours. "
            "Every finding is a question for the author; nothing was written to the map.\n"]
    print("\n".join(head + out))
    if failed:
        print(f"\n**Failing on:** {', '.join(failed)}")
        sys.exit(1)

if __name__ == "__main__":
    main(*sys.argv[1:])
