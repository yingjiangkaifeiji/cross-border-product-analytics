# -*- coding: utf-8 -*-
"""
GitHub 设备授权（device flow）+ 一键发布。
使用 GitHub CLI 的 OAuth 客户端 ID 走标准设备码流程：
脚本输出一次性代码 -> 用户在浏览器授权 -> 轮询换取令牌 -> 建仓并推送全部文件。
令牌只保存在内存中，不写入磁盘。
"""
import base64
import time
import webbrowser
from pathlib import Path

import requests

CLIENT_ID = "178c6fc778ccc68e1d6a"   # GitHub CLI 官方 OAuth App client_id（公开）
REPO_NAME = "cross-border-product-analytics"
ROOT = Path(__file__).resolve().parent


def api(method, url, token, **kw):
    h = {"Authorization": f"Bearer {token}",
         "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28"}
    r = requests.request(method, url, headers=h, timeout=30, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {url} -> {r.status_code} {r.text[:500]}")
    return r.json() if r.text else {}


# ---------- 1. 设备码 ----------
r = requests.post("https://github.com/login/device/code",
                  data={"client_id": CLIENT_ID, "scope": "repo"},
                  headers={"Accept": "application/json"}, timeout=30)
r.raise_for_status()
dc = r.json()
print("=== 请在浏览器完成授权 ===", flush=True)
print("一次性代码：", dc["user_code"], flush=True)
print("打开页面：", dc["verification_uri"], flush=True)
try:
    webbrowser.open(dc["verification_uri"])
    print("（已尝试自动打开浏览器）", flush=True)
except Exception:
    pass
print("授权完成前脚本会自动等待...", flush=True)

# ---------- 2. 轮询令牌 ----------
token = None
deadline = time.time() + 900
while time.time() < deadline:
    t = requests.post("https://github.com/login/oauth/access_token",
                      data={"client_id": CLIENT_ID,
                            "device_code": dc["device_code"],
                            "grant_type": "urn:ietf:params:oauth:grant-type:device_code"},
                      headers={"Accept": "application/json"}, timeout=30).json()
    err = t.get("error")
    if "access_token" in t:
        token = t["access_token"]
        print("授权成功，已获取访问令牌", flush=True)
        break
    if err == "authorization_pending":
        pass
    elif err == "slow_down":
        time.sleep(5)
    elif err in ("expired_token", "access_denied"):
        raise SystemExit(f"授权失败：{err}")
    time.sleep(dc.get("interval", 5))
if not token:
    raise SystemExit("等待超时，未完成授权")

# ---------- 3. 建仓 ----------
login = api("GET", "https://api.github.com/user", token)["login"]
repo_url = f"https://api.github.com/repos/{login}/{REPO_NAME}"
if requests.get(repo_url, headers={"Authorization": f"Bearer {token}"},
                timeout=30).status_code == 404:
    api("POST", "https://api.github.com/user/repos", token,
        json={"name": REPO_NAME,
              "description": "题目G 跨境电商选品与商品生命周期分析助手（毕鑫宇 202471002）",
              "private": False, "auto_init": False})
    print("仓库已创建", flush=True)
else:
    print("仓库已存在，将更新内容", flush=True)

# ---------- 4. 上传全部文件 ----------
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
blobs = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file():
        continue
    if any(part in SKIP_DIRS for part in path.parts):
        continue
    rel = path.relative_to(ROOT).as_posix()
    b = api("POST", f"{repo_url}/git/blobs", token,
            json={"content": base64.b64encode(path.read_bytes()).decode(),
                  "encoding": "base64"})
    blobs.append({"path": rel, "mode": "100644", "type": "blob", "sha": b["sha"]})
print("待提交文件数：", len(blobs), flush=True)

parent_sha = None
ref = requests.get(f"{repo_url}/git/ref/heads/main",
                   headers={"Authorization": f"Bearer {token}"}, timeout=30)
if ref.status_code == 200:
    parent_sha = ref.json()["object"]["sha"]
    base_tree = api("GET", f"{repo_url}/git/commits/{parent_sha}", token)["tree"]["sha"]
    tree = api("POST", f"{repo_url}/git/trees", token,
               json={"base_tree": base_tree, "tree": blobs})
else:
    tree = api("POST", f"{repo_url}/git/trees", token, json={"tree": blobs})

commit = api("POST", f"{repo_url}/git/commits", token, json={
    "message": "题目G 期末大作业完整交付：清洗/指标/看板/报告/过程材料",
    "tree": tree["sha"],
    "parents": [parent_sha] if parent_sha else []})
if parent_sha:
    api("PATCH", f"{repo_url}/git/refs/heads/main", token,
        json={"sha": commit["sha"], "force": False})
else:
    api("POST", f"{repo_url}/git/refs", token,
        json={"ref": "refs/heads/main", "sha": commit["sha"]})

print("=== 发布成功 ===", flush=True)
print("仓库地址：", f"https://github.com/{login}/{REPO_NAME}", flush=True)
