import json, sys, os, base64, urllib.request, urllib.error
sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

API = "https://api.github.com"
OWNER, REPO = "Mellowkai", "dsh-tablet-guide"
ROOT = os.path.expanduser("~/workspace/build/dsh-tablet-guide")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused")

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Accept": "application/vnd.github+json", "Content-Type": "application/json"})
    add_surrogate_to_request(req, "custom.github", allowed_hosts=["api.github.com", "github.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=60) as r:
            return r.status, read_json_response(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode() or "{}")

# verify identity + repo
st, me = call("GET", "/user")
print("user:", st, me.get("login"))
st, repo = call("GET", f"/repos/{OWNER}/{REPO}")
print("repo:", st, repo.get("full_name"), "empty:", repo.get("size"))

# collect files
files = []
for dp, dns, fns in os.walk(ROOT):
    if ".git" in dp: continue
    dns[:] = [d for d in dns if d != ".git"]
    for fn in fns:
        p = os.path.join(dp, fn)
        files.append(os.path.relpath(p, ROOT))
files.sort()
print("files:", files)

# init repo with README if empty
st, ref = call("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/main")
if st != 200:
    content = base64.b64encode(open(os.path.join(ROOT, "README.md"), "rb").read()).decode()
    st, r = call("PUT", f"/repos/{OWNER}/{REPO}/contents/README.md",
                 {"message": "dsh 平板教程", "content": content})
    print("init README:", st)
    st, ref = call("GET", f"/repos/{OWNER}/{REPO}/git/ref/heads/main")
base_sha = ref["object"]["sha"]
st, commit = call("GET", f"/repos/{OWNER}/{REPO}/git/commits/{base_sha}")
base_tree = commit["tree"]["sha"]
print("base:", base_sha[:7], base_tree[:7])

tree = []
for rel in files:
    data = open(os.path.join(ROOT, rel), "rb").read()
    st, blob = call("POST", f"/repos/{OWNER}/{REPO}/git/blobs",
                    {"content": base64.b64encode(data).decode(), "encoding": "base64"})
    assert st == 201, (rel, st, blob)
    tree.append({"path": rel, "mode": "100644", "type": "blob", "sha": blob["sha"]})
st, new_tree = call("POST", f"/repos/{OWNER}/{REPO}/git/trees",
                    {"base_tree": base_tree, "tree": tree})
print("tree:", st, new_tree.get("sha", "")[:7])
st, new_commit = call("POST", f"/repos/{OWNER}/{REPO}/git/commits",
    {"message": "README 加问答：为什么不用电脑/手机版、适用人群、阿里云大学生 300 额度",
     "tree": new_tree["sha"], "parents": [base_sha]})
print("commit:", st, new_commit.get("sha", "")[:7])
st, r = call("PATCH", f"/repos/{OWNER}/{REPO}/git/refs/heads/main",
             {"sha": new_commit["sha"]})
print("ref update:", st)
st, contents = call("GET", f"/repos/{OWNER}/{REPO}/contents")
print("root contents:", [c["name"] for c in contents] if isinstance(contents, list) else contents)
