"""Read-only documentation CI. Existing structural validator plus narrow semantic checks."""
import copy
import json
import os
import re
from pathlib import Path

import repo_flow


def require(condition, message):
    if not condition:
        raise ValueError(message)


def archive_value(ref, head):
    require(isinstance(ref, dict), "archive reference missing")
    commit, path, pointer = (ref.get(k) for k in ("commit", "path", "json_pointer"))
    require(isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit),
            "archive commit invalid")
    require(path == "CONTINUATION_STATE.json", "archive path invalid")
    require(pointer in ("/task", "/operation", "/authority", "/workspace"),
            "archive pointer invalid")
    repo_flow.git("merge-base", "--is-ancestor", commit, head)
    archived = json.loads(repo_flow.git("show", f"{commit}:{path}"))
    require(pointer[1:] in archived, "archive target missing")
    return archived[pointer[1:]]


def semantic(state, score, files, head):
    require(state.get("schema_version") == 1, "state schema invalid")
    require(state.get("repository") == {"name": repo_flow.REMOTE, "branch": "main"},
            "state repository invalid")
    refs = state["task"]["read"]
    require(len(refs) == len(set(refs)), "duplicate task reference")
    require(all(ref in files for ref in refs), "task reference missing")
    op = state["operation"]
    require(op["state"] in ("NONE", "RECONCILED"), "pending operation: hold")
    if op.get("id") == "LAP-D214-LOCAL-COMPILE-01":
        require(op["state"] == "RECONCILED" and op.get("consumed") is False
                and op.get("result") == "RETIRED_UNEXECUTED_OWNER_DEFERRED",
                "D214 retirement altered")
        require(op.get("disposition_path") in files, "D214 disposition missing")
        require("owner_local" not in state["task"], "stale owner-local handoff")
    for name, key in (("task", "history"), ("operation", "archive"),
                      ("authority", "history"), ("workspace", "history")):
        if key in state[name]:
            require(state[name][key].get("json_pointer") == "/" + name,
                    "archive section mismatch")
            archive_value(state[name][key], head)
    rows = [line.split("|")[1:-1] for line in score.splitlines()
            if re.match(r"^\| P0\.\d\d \|", line)]
    require(len(rows) == 20, "P0 row count invalid")
    ids = [row[0].strip() for row in rows]
    require(ids == [f"P0.{n:02d}" for n in range(1, 21)], "P0 row IDs invalid")
    points = []
    for row in rows:
        status, raw = row[2].strip(), row[-1].strip()
        require(status in ("PASS", "NOT_RUN", "OPEN", "HELD", "FAIL", "BLOCKED",
                           "PARTIAL", "DEFERRED", "REVIEW"), "P0 status invalid")
        require(raw == ("5" if status == "PASS" else "0"), "P0 points invalid")
        points.append(int(raw))
    total = next((line for line in score.splitlines()
                  if line.startswith("| **Total** |")), "")
    passed = sum(p == 5 for p in points)
    require(f"**{passed}/20 checks evidenced**" in total
            and f"**{sum(points)}/100**" in total, "P0 total invalid")
    return passed, sum(points)


def main():
    head = repo_flow.git("rev-parse", "HEAD")
    require(head == os.environ.get("EXPECTED_HEAD"), "checkout HEAD mismatch")
    files = repo_flow.snapshot(index=False)
    state = json.loads(repo_flow.git("show", "HEAD:CONTINUATION_STATE.json"))
    score = repo_flow.git("show", "HEAD:docs/PROJECT_STATUS_CURRENT.md")
    passed, points = semantic(state, score, files, head)
    bad = copy.deepcopy(state)
    bad["task"]["read"].append(bad["task"]["read"][0])
    try:
        semantic(bad, score, files, head)
    except ValueError as e:
        require(str(e) == "duplicate task reference", "unexpected negative result")
        print("PASS negative fixture: duplicate reference rejected")
    else:
        raise ValueError("negative fixture accepted")
    bad_score = re.sub(r"(\| P0\.01 \|[^\n]*\|) 5 \|", r"\1 0 |", score, count=1)
    require(bad_score != score, "negative score fixture not constructed")
    try:
        semantic(state, bad_score, files, head)
    except ValueError as e:
        require(str(e) == "P0 points invalid", "unexpected negative score result")
        print("PASS negative fixture: invalid P0 points rejected")
    else:
        raise ValueError("negative score fixture accepted")
    print(f"PASS semantic: {passed}/20; {points}/100; {len(state['task']['read'])} task references")
    print(f"State bytes: {len(repo_flow.git('cat-file', 'blob', files['CONTINUATION_STATE.json'], binary=True))}")
    repo_flow.validate(index=False)
    print(f"DOCUMENT_HEALTH_PASS {head}")


if __name__ == "__main__":
    main()
