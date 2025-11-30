#!/usr/bin/env python3

import os
import time
import json
import urllib.request
from threading import Thread
from flask import Flask, render_template

REPOS = [
    ("rbuysse/grombley", "main"),
    ("jart/cosmopolitan", "master"),
    ("curl/curl", "master"),
    ("neovim/neovim", "master"),
    ("rbuysse/grombley", "dev"),
    ("Snapchat/Valdi", "main")
]

POLL_INTERVAL = int(os.environ.get("POLL_INTERVAL", 300))
DEBUG = os.environ.get("DEBUG", "false").lower() == "true"

def get_checks(repo, sha, headers):
    failed = False
    found = False
    url_checks = f"https://api.github.com/repos/{repo}/commits/{sha}/check-runs?filter=latest"
    req_checks = urllib.request.Request(url_checks, headers=headers)
    try:
        with urllib.request.urlopen(req_checks) as response:
            data = json.load(response)
            check_runs = data.get("check_runs", [])
            for check in check_runs:
                found = True
                if check.get("conclusion") not in ("success", "neutral", "skipped"):
                    failed = True
    except urllib.error.HTTPError as e:
        if e.code != 422:
            print(f"Error fetching checks for {repo}: {e}")
    except Exception as e:
        print(f"Error fetching checks for {repo}: {e}")
    if not found:
        return "-"
    return "❌" if failed else "✅"

def get_latest_commit_sha(repo, branch, headers):
    url = f"https://api.github.com/repos/{repo}/commits/{branch}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req) as response:
            data = json.load(response)
            return data.get("sha")
    except Exception as e:
        print(f"Error fetching latest commit for {repo}: {e}")
        return None

def make_headers():
    GH_TOKEN = os.environ.get("GH_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if GH_TOKEN:
        headers["Authorization"] = f"Bearer {GH_TOKEN}"
    return headers

def poll_repos(results):
    global last_fetch_time
    headers = make_headers()
    while True:
        new_results = {}
        for repo, branch in REPOS:
            sha = get_latest_commit_sha(repo, branch, headers)
            key = (repo, branch)
            if not sha:
                new_results[key] = {"status": "Could not get latest commit SHA.", "sha": None}
                time.sleep(1)
                continue
            status = get_checks(repo, sha, headers)
            new_results[key] = {"status": status, "sha": sha}
            time.sleep(1)
        results.clear()
        results.update(new_results)
        last_fetch_time = time.strftime('%Y-%m-%d %H:%M:%S')
        time.sleep(POLL_INTERVAL)

def create_app(results):
    app = Flask(__name__)

    @app.route("/")
    def index():
            global last_fetch_time
            current_results = dict(results)
            updated = last_fetch_time
            def sort_key(item):
                status = item[1]["status"]
                if status == "❌":
                    sort_group = 0
                elif status == "✅":
                    sort_group = 1
                else:
                    sort_group = 2
                return (sort_group, item[0][0].lower(), item[0][1].lower())
            sorted_results = sorted(current_results.items(), key=sort_key)
            return render_template("template.html", results=sorted_results, updated=updated)

    return app


def main():
    global last_fetch_time
    results = {}
    last_fetch_time = time.strftime('%Y-%m-%d %H:%M:%S')

    if DEBUG:
        # Use mock data for template development
        results.update({
            ("rbuysse/grombley", "main"): {"status": "✅", "sha": "abc123"},
            ("jart/cosmopolitan", "master"): {"status": "❌", "sha": "def456"},
            ("curl/curl", "master"): {"status": "-", "sha": None},
            ("neovim/neovim", "master"): {"status": "✅", "sha": "ghi789"},
            ("rbuysse/grombley", "dev"): {"status": "❌", "sha": "jkl012"},
            ("Snapchat/Valdi", "main"): {"status": "✅", "sha": "mno345"},
        })
        print("DEBUG mode: Using mock data, polling disabled")
    else:
        # Start polling thread
        polling_thread = Thread(target=poll_repos, args=(results,), daemon=True)
        polling_thread.start()

    # Create and run Flask app
    app = create_app(results)
    print(f"Polling every {POLL_INTERVAL} seconds." if not DEBUG else "Server running on http://localhost:8080")
    app.run(host="0.0.0.0", port=8080)

if __name__ == "__main__":
    main()
