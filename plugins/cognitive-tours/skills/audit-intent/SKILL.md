---
name: "audit-intent"
description: "Check the map's intent (goals, user needs, features, decisions) and the repo's intent documents against what the code now does, in both directions: where a change may work against a stated goal, need or decision, and where the code moved on on purpose and the intent description is out of date. Reads the site's /api/data and the repo; reports one finding at a time and asks which it is; never writes to the map or the repo. Use when the user asks whether the code still matches their intent, which decisions or goals are out of date, or to check for intent drift or intent debt."
user-invocable: true
disable-model-invocation: false
---

# Audit Intent Skill

Purpose: the intent-layer counterpart to `/audit-waypoints` and
`/audit-tours`. Those check the map against the code (technical
drift). This one checks the **intent**, the reasons the code exists,
against what the code now does: the Triple Debt model's *intent
debt*. It finds two kinds of gap, and lets the user say which each
one is:

- **The code may work against the intent:** a change that goes
  against a stated goal, user need, decision or principle.
- **The intent may be out of date:** the code moved on deliberately,
  and the intent description no longer says what's true (a decision
  reversed, a need met another way, a feature reshaped).

It is read-only: it never writes waypoints, tours or edges, never
edits intent documents, never marks anything superseded and never
proposes code changes. The user decides what each finding is and makes
every change by hand, in the app or the repo.

Usage: `/audit-intent`, optionally `since YYYY-MM-DD` and/or
`site <url>`, e.g. `/audit-intent since 2026-11-01`.

## Setup

1. **Which site.** The map lives on a website, not in the repo, so
   this is the one thing the repo can't tell you. In order:
   - the `site <url>` argument, if given;
   - else a line `Cognitive Tours site: <url>` in the repo's
     `CLAUDE.local.md` or `CLAUDE.md`
     (`grep -h '^Cognitive Tours site:' CLAUDE.local.md CLAUDE.md 2>/dev/null | head -1`);
   - else ask for the site's address and wait. Once given, offer to
     remember it for this repo by adding that line to
     `CLAUDE.local.md`, but only if git ignores that file
     (`git check-ignore -q CLAUDE.local.md`). If it doesn't, offer to
     add `CLAUDE.local.md` to `.gitignore` first. Save nothing without
     a yes.

   Say which site you're using and where the address came from. Never
   write the address anywhere else (a tracked file, a commit, an
   issue): a site has no login, so its address is the key to editing
   its map.
2. **Read the map.** Fetch `<site>/api/data` with a plain GET
   (`curl -sS <site>/api/data`) into a scratch file and work from it
   with `jq`. It holds `waypoints` (`id`, `label`, `type`,
   `description`, `notes`, `filePath`), `edges` (`source`, `target`,
   `label`) and `tours`. This is a GET only; never POST, PUT or DELETE
   to the site. Say which site and how many waypoints and edges were
   read.
3. **Since when.** Use the `since` argument if given. Otherwise use the
   date of the newest `backups/backup-*.json` if there is one, or else
   30 days ago (intent drifts slowly, so the window is wider than the
   other audits'). Say which date you chose and why.

## 1. Gather the intent

- **From the map:** every Goal, User Need, Feature and ADR waypoint
  (label, description, notes, file path), and their edges to Code
  Components and Tests: *motivates*, *supported by*, *implemented by*,
  *leads to*, *validates*, and labels that mean the same (e.g.
  "implemented in", "addressed by", "validated by").
- **From the repo, if present:** a constitution
  (`.specify/memory/constitution.md` or similar), specs (`specs/`), ADR
  files (`docs/adr/`, or the files ADR waypoints point at), and a
  "Key decisions" or similar section of `CLAUDE.md`, `AGENTS.md` or the
  README. Read only what exists; don't go looking further.

## 2. Gather the change

- `git log --since='<date> 00:00' --name-only --format='%h %ad %s' --date=short`
  (the `00:00` matters: a bare date means that day at the current
  time): the commits and the files they changed.
- If `.bram/worklist-history/` (or, in older Bram projects,
  `resources/worklist-history/`) exists, read the `.md` entries in
  that window: each committed item's before/after text is the best
  record of **why** a change was made, and so of whether a departure
  from the intent was deliberate.

## 3. Match them

Connect each change to the intent it could touch, two ways:

- **Through the map's links:** a changed file → the Code Component or
  Test waypoint with that file path → the Feature, ADR, User Need or
  Goal linked to it (follow the edges up, one or two steps).
- **By subject:** a commit or worklist entry about the same thing a
  decision, need or principle talks about, even with no link (e.g. a
  commit "the suggest skills now add what you approve" and an ADR
  "skills should never write to the map").

Keep only concrete gaps: a stated intent (quote it) and a change (a
commit, a file and line, or a worklist "why") that disagree. Do not
flag:

- intent that is simply not implemented yet (a Goal still being worked
  toward is not drift);
- an ADR for describing history: an ADR that a later decision
  replaced is a finding only if nothing on the map or in the repo says
  it was replaced (no *supersedes* edge, no "Superseded" or "Reversed"
  note, no newer ADR);
- style, tone or wording.

For each gap, judge which it looks like:

- **works against the intent:** nothing in the commit messages or the
  worklist history says the departure was meant;
- **intent out of date:** the history says the change was deliberate
  (it names the old intent, gives a reason, or the user chose it);
- **or both / can't tell:** say so rather than guess.

## 4. Report, one finding at a time

First, one line with the counts: how many intent waypoints and
documents were read, how many commits, and how many findings.

Then present the first finding in this format, with nothing else asked
or implied:

```
[<type>] <label>  (or the intent file and section)
   Intent: "<the stated intent, quoted>"
   Change: <commit hash, date and subject; file:line; the worklist "why", quoted>
   Looks like: <works against the intent | intent out of date | both, or can't tell>, because <one sentence>
   Which is it?
```

Then stop and wait. The user answers which it is, or says "next". Take
their answer as the verdict; don't argue it. When they come back
("next", "done, what's next"), present the next finding in the same
format. When there are no more, say so explicitly ("that's all of
them").

Do not ask which ones to fix, and do not offer to apply anything. If
the user says the intent is out of date, the fix is theirs: rewrite
the waypoint in the app, add a *supersedes* edge and a new ADR
waypoint, or edit the intent document. If they say the code works
against the intent, the fix is a code change they decide on, outside
this skill.

## When the user asks for a draft

Fact fixes (a name, a date, a commit, a file path) can be given
directly as the corrected text.

New or rewritten **intent text** (a goal, a need, a decision and its
reasons) is the user's to write: stating intent in their own words is
how they own it. If the user asks for one, first nudge once, briefly,
to try it themselves (e.g. "Try a sentence first: what did you decide,
and why? I'll react to it"). If they still want a draft, give one,
short, marked as a draft to edit rather than paste, and suggest they
note "drafted with Claude" in the waypoint's Notes.

## Never

- Write to the map in any way: no POST, PUT or DELETE to the site, no
  edits to the app's database files, no scripts that do either.
- Edit intent documents, specs, ADRs or code, or offer to.
- Decide a finding's verdict for the user, or present more than one
  finding at a time.
