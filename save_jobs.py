"""Commits jobs.json by merging entries, so two copies of it can never end in a Git conflict."""
import json, os, subprocess, time

def git(*args, check=True):
    return subprocess.run(["git", "-c", "user.name=bot", "-c", "user.email=bot@users.noreply.github.com", *args],
                          check=check, capture_output=True, text=True, timeout=120)

def merge(theirs, ours):
    out = {**theirs, **ours}
    for key, job in theirs.items():
        if job.get("in_csv") and "title" in out[key]:
            out[key] = dict(out[key], in_csv=True)
    return out

def push(tries=5):
    if not os.path.exists("jobs.json"):
        return
    for attempt in range(tries):
        try:
            with open("jobs.json") as f:
                ours = json.load(f)
            git("fetch", "origin", "main")
            # move to the latest commit without touching the files on disk
            git("reset", "origin/main")
            saved = git("show", "origin/main:jobs.json", check=False)
            theirs = json.loads(saved.stdout) if saved.returncode == 0 else {}
            # marks made while this run was going
            git("checkout", "origin/main", "--", "marks", check=False)
            with open("jobs.json", "w") as f:
                json.dump(merge(theirs, ours), f, indent=1)
            git("add", "jobs.json")
            if git("diff", "--cached", "--quiet", check=False).returncode:
                git("commit", "-m", "update jobs")
                git("push", "origin", "HEAD:main")
            return
        except subprocess.CalledProcessError as e:
            if attempt == tries - 1:
                raise RuntimeError(f"Could not save jobs.json: {e.stderr[-300:]}")
            time.sleep(5 * (attempt + 1))

if __name__ == "__main__":
    push()
