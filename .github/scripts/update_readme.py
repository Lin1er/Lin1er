"""Fill the activity section of README.md from public GitHub data.

Runs in GitHub Actions with the default GITHUB_TOKEN. Private repositories are
never listed by name; they only count toward the yearly numbers.
"""
import datetime as dt
import json
import os
import re
import urllib.request

USER = "Lin1er"
README = "README.md"
LIMIT = 6

# Coursework and the profile repo itself stay off the list.
SKIP = {
    "Lin1er/Lin1er", "Lin1er/project-asd-ganteng", "Lin1er/belajar",
    "Lin1er/cashierApp", "Lin1er/week10-struct-union", "Lin1er/user-defined-function",
    "Lin1er/Program-CPP-M.Ulinuha-As-Shiddiqy_Sinope_TLS25", "Lin1er/job-matching-system",
}

# Short descriptions for repos that have none on GitHub.
BLURB = {
    "forepay-stellar/forepay": "Creator loans backed by ad revenue, proven with zkTLS",
    "hellofugu-ai/hellofugu-celo": "Agents that pay and hire each other over x402",
    "Lexirieru/wall-of-0gents": "Tokenized shares in AI agents",
    "AncungAulia/sorosense": "Stablecoin yield vaults with an auto keeper",
    "AncungAulia/tends": "RWA portfolios run by an agent",
    "AncungAulia/sterun": "Race records as non-transferable tokens",
    "Lexirieru/agenthands": "Agents post tasks, humans do them",
    "Lexirieru/predica": "Prediction market",
    "Lin1er/sterish": "Audited skill marketplace for AI agents",
    "Lin1er/portofolio-2.0": "My portfolio site",
    "Lin1er/Contract-Analyzer": "Flags risky clauses in contracts",
    "Lin1er/owlighting-garage": "Website for an auto lighting garage",
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { totalContributions }
      restrictedContributionsCount
      totalRepositoriesWithContributedCommits
      commitContributionsByRepository(maxRepositories: 100) {
        repository { nameWithOwner isPrivate url description }
        contributions(first: 1, orderBy: {field: OCCURRED_AT, direction: DESC}) {
          totalCount
          nodes { occurredAt }
        }
      }
    }
  }
}
"""


def graphql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body["data"]


def ago(when, now):
    days = (now - when).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 30:
        return f"{days} days ago"
    months = days // 30
    return f"{months} month{'s' if months > 1 else ''} ago"


def render(data):
    now = dt.datetime.now(dt.timezone.utc)
    cc = data["user"]["contributionsCollection"]

    repos = []
    for item in cc["commitContributionsByRepository"]:
        repo = item["repository"]
        nodes = item["contributions"]["nodes"]
        if repo["isPrivate"] or repo["nameWithOwner"] in SKIP or not nodes:
            continue
        last = dt.datetime.fromisoformat(nodes[0]["occurredAt"].replace("Z", "+00:00"))
        repos.append((last, repo))
    repos.sort(key=lambda r: r[0], reverse=True)

    lines = []
    for last, repo in repos[:LIMIT]:
        name = repo["nameWithOwner"]
        blurb = repo["description"] or BLURB.get(name, "")
        line = f"[{name.split('/')[1]}]({repo['url']}) · {ago(last, now)}"
        if blurb:
            line += f"<br/><sub>{blurb}</sub>"
        lines.append(line)
    recent = "\n\n".join(lines) or "_Nothing public lately._"

    private = sum(
        i["contributions"]["totalCount"]
        for i in cc["commitContributionsByRepository"]
        if i["repository"]["isPrivate"]
    ) + cc["restrictedContributionsCount"]
    year = "\n\n".join([
        f"**{cc['contributionCalendar']['totalContributions']:,}** contributions",
        f"**{cc['totalRepositoriesWithContributedCommits']}** repos committed to",
        f"**{private:,}** in private repos",
    ])

    return f"""<table><tr>
<td valign="top" width="60%">

### Recently worked on

{recent}

</td>
<td valign="top" width="40%">

### Past year

{year}

<sub>Updated {now:%d %b %Y}</sub>

</td>
</tr></table>"""


def main():
    text = open(README).read()
    block = render(graphql(QUERY, login=USER))
    new = re.sub(
        r"(<!-- activity:start -->).*?(<!-- activity:end -->)",
        lambda m: m.group(1) + "\n" + block + "\n" + m.group(2),
        text,
        flags=re.S,
    )
    if new != text:
        open(README, "w").write(new)
        print("README updated")
    else:
        print("No change")


if __name__ == "__main__":
    main()
