"""Record an emailed decision on a review item.

Runs when someone comments on an issue. The workflow lets only the repository owner's comments
through. COMMENT and ISSUE come from the environment. Only the first line of the comment counts,
so an email signature or a quoted message below it is ignored.
"""
import os
import re

import rule_sources as rs


def parse(comment):
    line = next((l.strip().strip("`*") for l in comment.splitlines() if l.strip()), "")
    m = re.match(r"(include|yes|skip|no|title)\b\s*[:.,-]?\s*(.*)$", line, re.I)
    if not m:
        return None, ""
    word = {"yes": "include", "no": "skip"}.get(m[1].lower(), m[1].lower())
    text = m[2].strip().strip("`*")
    return (None, "") if word == "title" and not text else (word, text)


def main():
    n = int(os.environ["ISSUE"])
    issue = rs.github("GET", f"/issues/{n}")
    entry = rs.unpack(issue["body"])
    if issue["user"]["login"] != rs.BOT or not entry:
        print("Not a review item.")
        return
    word, text = parse(os.environ["COMMENT"])
    reply = lambda body: rs.github("POST", f"/issues/{n}/comments", {"body": body})
    labels = {l["name"] for l in issue["labels"]}
    if not word:
        reply("That reply was not understood. Start the first line with `include`, `title:` or `skip`.")
    elif word == "skip":
        if rs.INCLUDE_LABEL in labels:
            rs.github("DELETE", f"/issues/{n}/labels/{rs.INCLUDE_LABEL}")
        rs.github("PATCH", f"/issues/{n}", {"state": "closed", "state_reason": "not_planned"})
        print("changed" if rs.INCLUDE_LABEL in labels else "skipped")
    elif entry.get("kind") == "source":
        rs.github("POST", f"/issues/{n}/labels", {"labels": ["source-approved"]})
        reply("Approved. This stays open until the source is added.")
    else:
        if word == "title":
            entry["title"] = text[:240]
        elif text:
            entry["summary"] = text[:400]
        if rs.HOLD.search(entry["title"] + " " + entry["summary"]):
            reply("The title or summary names a jurisdiction, and this page is public. Reply `title: ...` with neutral wording.")
            return
        body = rs.DATA.sub(lambda _: rs.pack(entry), issue["body"].replace("\r\n", "\n"))
        rs.github("PATCH", f"/issues/{n}", {"body": body, "state": "closed", "state_reason": "completed"})
        rs.github("POST", f"/issues/{n}/labels", {"labels": [rs.INCLUDE_LABEL]})
        reply("Approved. It will be on the page in a few minutes. Reply `skip` to take it off again.")
    if word:
        # Rebuild now so the decision shows without waiting for the next run.
        rs.github("POST", "/actions/workflows/updates.yml/dispatches", {"ref": "main"})


if __name__ == "__main__":
    main()
