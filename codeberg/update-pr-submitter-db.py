#!/usr/bin/env python
# vim:fileencoding=utf-8
# Create or update JSON mapping of email->codeberg for pull request
# submitters
# 2-clause BSD licensed

import json
import os
import os.path
import sys

import requests

from codebergapi import CodebergAPI


def main(proxied_maints_json="proxied-maints.json", last_pr="proxied-maints-last-pr"):
    maints = {}
    try:
        with open(proxied_maints_json) as pm_f:
            maints = json.load(pm_f)
    except OSError:
        pass

    start_page = 1
    last_pr_num = 1
    if last_pr is not None:
        try:
            with open(last_pr) as f:
                last_pr_num = int(f.read().strip())
                start_page = last_pr_num // 50
        except OSError:
            pass

    with open(os.path.expanduser("~/.codeberg-token")) as f:
        api_token = f.read().strip()

    with CodebergAPI("gentoo", "gentoo", api_token) as cb:
        try:
            for pr in cb.pulls(state="all", sort="oldest", page=start_page):
                if pr['number'] <= last_pr_num:
                    continue
                print(f"PR #{pr['number']:04d}", end=" ", flush=True)

                pr_user = pr["user"]["login"]
                if pr_user not in maints.values():
                    commits = list(cb.commits(pr["number"]))
                    if len(commits) == 0:
                        continue

                    need_confirm = False
                    c1 = commits[0]
                    attributed = c1["committer"]
                    attributed_c = c1["commit"]["committer"]

                    if attributed is None:
                        attributed = c1["author"]
                        attributed_c = c1["commit"]["author"]

                    if attributed is None:
                        # Codeberg wasn't able to match the committer nor
                        # author fields to a user name. Prefer suggesting
                        # the committer email matched to the PR submitter
                        # login over the author email
                        print()
                        print(pr["html_url"])
                        print(pr["patch_url"])
                        print(f"PR #{pr['number']}: commit not matched to a user")
                        attributed = pr["user"]
                        attributed_c = c1["commit"]["committer"]
                        if attributed['login'] == 'Ghost':
                            # Deleted user
                            continue
                        print(
                            f"{attributed_c['email']} ({attributed_c['name']}) -> {attributed['login']} ({attributed['full_name']})"
                        )
                        need_confirm = True

                    if attributed["login"] != pr_user and c1["author"]["login"] == pr_user:
                        attributed = c1["author"]
                        attributed_c = c1["commit"]["author"]

                    if attributed["login"] == pr_user:
                        print(f"\n{attributed_c['email']} -> {attributed['login']}")
                    else:
                        # In this case: committer, author, and PR
                        # submitter are all matched to three different
                        # Codeberg users.
                        print()
                        print(pr["html_url"])
                        print(pr["patch_url"])
                        print(
                            "PR submitter matches none of committer or author users. Skipping."
                        )
                        continue

                    if need_confirm:
                        escape = False
                        while True:
                            resp = input("-> Proceed? [Y/n]")
                            if resp.lower() == "y" or not resp:
                                break
                            elif resp.lower() == "n":
                                escape = True
                                break
                        if escape:
                            continue
                    maints[attributed_c["email"]] = attributed["login"]
                last_pr_num = pr['number']
        except (
            requests.exceptions.HTTPError,
            requests.exceptions.RetryError,
            requests.exceptions.ConnectionError,
        ):
            import traceback
            traceback.print_exc()
            print('dumping found records')


    with open(proxied_maints_json, "w") as pm_f:
        json.dump(maints, pm_f, indent=2)

    with open(last_pr, "w") as f:
        f.write(str(last_pr_num))

    print("")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
