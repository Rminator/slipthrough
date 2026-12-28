"""Collect Claude's checks for study 3 through Claude Code, on a Claude plan. Adapted from finready's study v3.

    python study3_run.py trial               # 3 calls, one per model, on the old taxi prompt: how much usage is needed?
    python study3_run.py go --max-calls 10   # ask up to 10 questions; repeat until done
    python study3_run.py status              # contacts nobody

Every call is a new session with no tools, project files, memory or settings. API keys are removed from the
environment, so nothing is billed to an API account. Replies are saved as they arrive; stop and rerun freely.
"""
import argparse, datetime as dt, json, os, subprocess, tempfile
from study3 import ARMS, FINGERPRINT, MODELS, ROOT, connect, draft_prompt, drafts, fingerprint, parse_suite, revision_prompt, sha

TAG, EFFORT, MAX_OUTPUT, TIMEOUT_S, TRIES = "prereg-study3", "medium", 32000, 1800, 3
FROZEN = ["DESIGN_STUDY3.md", "pyproject.toml", "slipthrough", "study3.py", "study3_run.py", "study3_score.py", "prepare_study3.py", "snapshots"]
FLAGS = ["--effort", EFFORT, "--output-format", "stream-json", "--verbose", "--system-prompt", "", "--tools", "", "--safe-mode",
         "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
KEEP_ENV = {"PATH", "HOME", "USER", "LOGNAME", "SHELL", "TMPDIR", "LANG", "LC_ALL", "TERM", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY",
            "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_OAUTH_TOKEN"}


class Stop(RuntimeError):
    """The run stops here; everything so far is saved."""


def claude(args, text=""):
    env = {k: v for k, v in os.environ.items() if k in KEEP_ENV} | {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(MAX_OUTPUT),
          "DISABLE_AUTOUPDATER": "1", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
    with tempfile.TemporaryDirectory(prefix="work") as empty:
        return subprocess.run(["claude", *args], input=text, cwd=empty, env=env, capture_output=True, text=True, timeout=TIMEOUT_S).stdout


def check_signin():
    try:
        version, auth = claude(["--version"]).strip(), json.loads(claude(["auth", "status"]))
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        raise Stop(f"Claude Code did not answer: {e}") from e
    if not auth.get("loggedIn") or auth.get("authMethod") not in ("claude.ai", "oauth_token") or auth.get("apiProvider") != "firstParty":
        raise Stop("Claude Code is not signed in with a Claude plan. Run `claude auth login` and choose your Claude account.")
    return version


def read_reply(stdout, model):
    """status: "ok", "invalid" (a reply without usable checks) or "error" (no reply, a technical fault)."""
    events = [json.loads(x) for x in stdout.splitlines() if x.strip()]
    d = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if d is None:
        raise ValueError("no result")
    text, usage = d.get("result") or "", d.get("usage") or {}
    if d.get("api_error") == "usage_limit_reached" or d.get("api_error_status") == 429:
        raise Stop(f"The Claude plan's limit is reached: {text} Run this again after it resets.")
    if d.get("api_error_status") in (401, 403):
        raise Stop(f"Claude Code rejected the sign-in: {text}")
    final = d.get("stop_reason") == "refusal" or d.get("api_error") == "max_output_tokens"
    if not final and (d.get("is_error") or sorted(d.get("modelUsage") or {}) != [model]):
        status = "error"
    else:
        status = "ok" if not final and d.get("num_turns") == 1 and parse_suite(text) else "invalid"
    return {"status": status, "text": text, "model": ",".join(sorted(d.get("modelUsage") or {})), "stop": str(d.get("api_error") or d.get("stop_reason") or ""),
            "input_tokens": sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "output_tokens": usage.get("output_tokens") or 0,
            "paid_credits": any((e.get("rate_limit_info") or {}).get("isUsingOverage") for e in events if e.get("type") == "rate_limit_event")}


def ask(model, prompt):
    try:
        return read_reply(claude(["-p", "--model", model, *FLAGS], prompt), model)
    except (ValueError, subprocess.TimeoutExpired) as e:
        return {"status": "error", "text": "", "model": "", "stop": type(e).__name__, "input_tokens": 0, "output_tokens": 0, "paid_credits": False}


def check_tag():
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    local = git("rev-parse", TAG + "^{commit}")
    if local.returncode or local.stdout.strip() not in git("ls-remote", "--tags", "origin", TAG, TAG + "^{}").stdout.split():
        raise Stop(f"The tag {TAG} is not on GitHub, or not in this copy. The plan must be locked before any model runs.")
    if git("diff", "--quiet", TAG, "--", *FROZEN).returncode:
        raise Stop(f"The plan or code differs from {TAG}.")


class Log:
    """Replies on disk. A call is settled by a usable reply, or by TRIES replies without usable checks."""

    def __init__(self, path):
        self.path, self.ok, self.bad, self.errors = path, {}, {}, {}
        for line in path.read_text().splitlines() if path.exists() else []:
            self._count(json.loads(line))

    def _count(self, r):
        c = r["call"]
        if r["status"] == "ok": self.ok[c] = r
        elif r["status"] == "invalid": self.bad[c] = self.bad.get(c, 0) + 1
        else: self.errors[c] = self.errors.get(c, 0) + 1

    def add(self, r):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f: f.write(json.dumps(r, ensure_ascii=False) + "\n")
        self._count(r)

    def settled(self, c): return c in self.ok or self.bad.get(c, 0) >= TRIES
    def suite(self, c): return parse_suite(self.ok[c]["text"]) if c in self.ok else []


def calls():
    """(call id, draft id, model, dataset, arm). A draft comes just before its own revisions."""
    return [(f"{i}/{arm}", i, m, d, arm) for i, m, d in drafts() for arm in ("draft", *ARMS)]


def run(log, max_calls, version, asker=ask):
    asked = 0
    for call, draft, m, dataset, arm in calls():
        if log.settled(call): continue
        con, jan, _ = connect(dataset)
        prompt = draft_prompt(con, dataset) if arm == "draft" else revision_prompt(con, jan, draft, dataset, arm, log.suite(f"{draft}/draft"))
        con.close()
        while not log.settled(call):
            if asked >= max_calls: return False
            if log.errors.get(call, 0) > TRIES: raise Stop(f"{call} failed {TRIES + 1} times for technical reasons. See {log.path}.")
            r = asker(MODELS[m], prompt)
            asked += 1
            log.add({"call": call, **r, "prompt_sha256": sha(prompt), "claude_code": version, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
            if r["paid_credits"]: raise Stop("Paid usage credits covered that call. Turn them off in Claude under Settings > Usage before going on.")
    return True


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("action", choices=["trial", "go", "status"]); ap.add_argument("--max-calls", type=int, default=10)
    a = ap.parse_args()
    log = Log(ROOT / "checks/study3/replies.jsonl")
    try:
        if a.action == "trial":
            version, tlog = check_signin(), Log(ROOT / "checks/study3/trial.jsonl")
            for m, model in MODELS.items():
                r = ask(model, (ROOT / "checks/ai/PROMPT.md").read_text())
                tlog.add({"call": f"trial-{m}", **r, "claude_code": version})
                print(f"{m}: {r['status']}, {r['input_tokens']} tokens in, {r['output_tokens']} out" + (" (PAID CREDITS USED)" if r["paid_credits"] else ""))
                if r["paid_credits"]: raise Stop("Paid usage credits covered that call. Turn them off in Claude under Settings > Usage.")
        elif a.action == "go":
            check_tag()
            for d, want in FINGERPRINT.items():
                if not (ROOT / f"data/{d}.duckdb").exists() or fingerprint(d) != want:
                    raise Stop(f"The {d} data is missing or differs from the study's. Run `python prepare_study3.py {d}`.")
            version = check_signin()
            seen = {r["claude_code"] for r in log.ok.values()}
            if seen - {version}: raise Stop(f"Claude Code changed from {seen} to {version}. Reinstall the earlier version first.")
            if run(log, a.max_calls, version): print("All replies are in. Next: python study3_score.py")
    except Stop as e:
        print(f"Stopped: {e}")
    except KeyboardInterrupt:
        print("Stopped. Every finished reply is saved.")
    print(f"{sum(log.settled(c[0]) for c in calls())} of {len(calls())} calls done.")


if __name__ == "__main__":
    main()
