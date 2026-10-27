#!/usr/bin/env python3
"""Fetch PR comments, reviews, and inline review threads from GitHub."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from typing import Any

AUTHOR_COMMENT_FIELDS = """
  id
  body
  createdAt
  updatedAt
  author { login }
"""

# Each PR connection paginates independently; a combined query would refetch
# the first page of any connection that finished before the others.
CONNECTION_FIELDS = {
    "comments": AUTHOR_COMMENT_FIELDS,
    "reviews": """
      id
      state
      body
      submittedAt
      author { login }
    """,
    "reviewThreads": f"""
      id
      isResolved
      isOutdated
      path
      line
      diffSide
      startLine
      startDiffSide
      originalLine
      originalStartLine
      resolvedBy {{ login }}
      comments(first: 100) {{
        pageInfo {{ hasNextPage endCursor }}
        nodes {{ {AUTHOR_COMMENT_FIELDS} }}
      }}
    """,
}

PR_CONNECTION_QUERY = """\
query($owner: String!, $repo: String!, $number: Int!, $cursor: String) {{
  repository(owner: $owner, name: $repo) {{
    pullRequest(number: $number) {{
      number
      url
      title
      state
      {name}(first: 100, after: $cursor) {{
        pageInfo {{ hasNextPage endCursor }}
        nodes {{ {fields} }}
      }}
    }}
  }}
}}
"""

THREAD_COMMENTS_QUERY = f"""\
query($id: ID!, $cursor: String) {{
  node(id: $id) {{
    ... on PullRequestReviewThread {{
      comments(first: 100, after: $cursor) {{
        pageInfo {{ hasNextPage endCursor }}
        nodes {{ {AUTHOR_COMMENT_FIELDS} }}
      }}
    }}
  }}
}}
"""


def _run(cmd: list[str], stdin: str | None = None) -> str:
    proc = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "command failed")
    return proc.stdout


def _run_json(cmd: list[str], stdin: str | None = None) -> dict[str, Any]:
    return json.loads(_run(cmd, stdin=stdin))


def _ensure_auth() -> None:
    try:
        _run(["gh", "auth", "status"])
    except RuntimeError as exc:
        raise RuntimeError("gh auth is required; run `gh auth status` / `gh auth login`") from exc


def _current_branch_pr() -> tuple[str, str, int]:
    # The PR lives in the base repository; for a fork PR the head repository
    # has no such PR number.
    pr = _run_json(["gh", "pr", "view", "--json", "number,url"])
    match = re.match(r"https://[^/]+/([^/]+)/([^/]+)/pull/(\d+)", pr["url"])
    if not match:
        raise RuntimeError(f"unexpected PR url: {pr['url']}")
    return match.group(1), match.group(2), int(match.group(3))


def _graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    cmd = ["gh", "api", "graphql", "-F", "query=@-"]
    for key, value in variables.items():
        if value is None:
            continue
        flag = "-F" if isinstance(value, int) else "-f"
        cmd += [flag, f"{key}={value}"]
    payload = _run_json(cmd, stdin=query)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"], indent=2))
    return payload["data"]


def _fetch_connection(owner: str, repo: str, number: int, name: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    query = PR_CONNECTION_QUERY.format(name=name, fields=CONNECTION_FIELDS[name])
    nodes: list[dict[str, Any]] = []
    cursor = None
    while True:
        pr = _graphql(query, {"owner": owner, "repo": repo, "number": number, "cursor": cursor})["repository"]["pullRequest"]
        if pr is None:
            raise RuntimeError(f"PR {owner}/{repo}#{number} not found")
        conn = pr.pop(name)
        nodes.extend(conn["nodes"])
        if not conn["pageInfo"]["hasNextPage"]:
            return pr, nodes
        cursor = conn["pageInfo"]["endCursor"]


def _complete_thread_comments(thread: dict[str, Any]) -> None:
    conn = thread["comments"]
    nodes = conn["nodes"]
    page_info = conn["pageInfo"]
    while page_info["hasNextPage"]:
        data = _graphql(THREAD_COMMENTS_QUERY, {"id": thread["id"], "cursor": page_info["endCursor"]})
        page = data["node"]["comments"]
        nodes.extend(page["nodes"])
        page_info = page["pageInfo"]
    thread["comments"] = {"nodes": nodes}


def _fetch_all(owner: str, repo: str, number: int) -> dict[str, Any]:
    pr, conversation_comments = _fetch_connection(owner, repo, number, "comments")
    _, reviews = _fetch_connection(owner, repo, number, "reviews")
    _, review_threads = _fetch_connection(owner, repo, number, "reviewThreads")
    for thread in review_threads:
        _complete_thread_comments(thread)

    return {
        "pull_request": {**pr, "owner": owner, "repo": repo},
        "conversation_comments": conversation_comments,
        "reviews": reviews,
        "review_threads": review_threads,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner")
    parser.add_argument("--repo")
    parser.add_argument("--number", type=int)
    args = parser.parse_args()

    _ensure_auth()
    if args.owner or args.repo or args.number:
        if not (args.owner and args.repo and args.number):
            raise RuntimeError("pass --owner, --repo, and --number together")
        owner, repo, number = args.owner, args.repo, args.number
    else:
        owner, repo, number = _current_branch_pr()

    result = _fetch_all(owner, repo, number)
    json.dump(result, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
