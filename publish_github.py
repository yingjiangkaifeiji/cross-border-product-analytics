# -*- coding: utf-8 -*-
"""
GitHub 发布脚本：通过 GitHub REST Git Data API 一次性创建仓库并提交全部文件，
无需本地安装 git。Token 仅从环境变量 GH_TOKEN 读取，不写入任何文件。
用法：
  $env:GH_TOKEN="你的token"; python publish_github.py
"""
import os
import base64
from pathlib import Path
import requests

REPO_NAME = "cross-border-product-analytics"
ROOT = Path(__file__).resolve().parent
TOKEN = os.environ.get("GH_TOKEN", "").strip()
if not TOKEN:
    raise SystemExit("未检测到环境变量 GH_TOKEN，请先设置后再运行。")
H = {"Authorization": f"Bearer {TOKEN}",
     "Accept": "application/vnd.github+json",
     "X-GitHub-Api-Version": "2022-11-28"}


def api(method, url, **kw):
    r = requests.request(method, url, headers=H, timeout=30, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"{method} {url} -> {r.status_code} {r.text[:500]}")
    return r.json() if r.text else {}


# 1. 身份与仓库
user = api("GET", "https://api.github.com/user")
login = user["login"]
repo_url = f"https://api.github.com/repos/{login}/{REPO_NAME}"
repo = requests.get(repo_url, headers=H, timeout=30)
if repo.status_code == 404:
    api("POST", "https://api.github.com/user/repos",
        json={"name": REPO_NAME, "description":
              "题目G 跨境电商选品与商品生命周期分析助手（毕鑫宇 202471002）",
              "private": False, "has_issues": True, "auto_init": False})
    print("仓库已创建")
else:
    print("仓库已存在，将更新内容")

# 2. 收集文件并创建 blob
SKIP_DIRS = {".git", "__pycache__", ".idea", ".vscode"}
blobs = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file():
        continue
    rel = path.relative_to(ROOT).as_posix()
    if any(part in SKIP_DIRS for part in path.parts):
        continue
    data = path.read_bytes()
    b = api("POST", f"https://api.github.com/repos/{login}/{REPO_NAME}/git/blobs",
            json={"content": base64.b64encode(data).decode(), "encoding": "base64"})
    blobs.append({"path": rel, "mode": "100644", "type": "blob", "sha": b["sha"]})
print("待提交文件数：", len(blobs))

# 3. 建 tree（基于当前默认分支，若有）
parent_sha = None
ref = requests.get(f"{repo_url}/git/ref/heads/main", headers=H, timeout=30)
if ref.status_code == 200:
    parent_sha = ref.json()["object"]["sha"]
    base_tree = api("GET", f"{repo_url}/git/commits/{parent_sha}")["tree"]["sha"]
    tree = api("POST", f"{repo_url}/git/trees",
               json={"base_tree": base_tree, "tree": blobs})
else:
    tree = api("POST", f"{repo_url}/git/trees", json={"tree": blobs})

# 4. commit 并更新/创建分支
commit = api("POST", f"{repo_url}/git/commits", json={
    "message": "题目G 期末大作业完整交付：清洗/指标/看板/报告/过程材料",
    "tree": tree["sha"],
    "parents": [parent_sha] if parent_sha else []})
if parent_sha:
    api("PATCH", f"{repo_url}/git/refs/heads/main",
        json={"sha": commit["sha"], "force": False})
else:
    api("POST", f"{repo_url}/git/refs",
        json={"ref": "refs/heads/main", "sha": commit["sha"]})

web = f"https://github.com/{login}/{REPO_NAME}"
print("发布成功，仓库地址：", web)
print("看板直达：", web + "/blob/main/03_应用/选品看板.html")
