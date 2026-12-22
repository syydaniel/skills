#!/usr/bin/env python3
"""从 data/skills.json 生成这个仓库的说明、插件市场和安装名单，并同步各 skill 仓库 README 里的共用部分。

    python3 scripts/sync.py                 # 更新本仓库
    python3 scripts/sync.py --check         # 只检查是不是最新（CI 用）
    python3 scripts/sync.py --repos ../     # 顺带更新 ../<仓库>/README.md 里 series 标记之间的内容

各仓库 README 里有三段由它维护，标记之外的内容一个字都不动：
    series:head   标题下面的横幅
    series:card   第一个二级标题之前的「一眼看懂」
    series:foot   许可之前的「搭着用」
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data" / "skills.json").read_text("utf-8"))
SKILLS, GROUPS = D["skills"], D["groups"]
BY = {s["repo"]: s for s in SKILLS}
ME = "syydaniel"
GH = f"https://github.com/{ME}"
ART = f"https://raw.githubusercontent.com/{ME}/{ME}/main/assets"
HUB = f"{GH}/skills"
SPACE = "https://space.bilibili.com/437321627"
RAW = f"https://raw.githubusercontent.com/{ME}/skills/main/install.sh"
EXTRA = {"awesome-code-animation": "代码画风图鉴", "skills": "总表"}


def link(repo, bold=False):
    name = BY[repo]["name"] if repo in BY else EXTRA[repo]
    t = f"[{name}]({GH}/{repo})"
    return f"**{t}**" if bold else t


def picture(path, alt, width):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{ART}/{path}-dark.svg">'
            f'<img src="{ART}/{path}-light.svg" width="{width}" alt="{alt}"></picture>')


def film(s, key="film"):
    return f"[{s[key][1]}](https://www.bilibili.com/video/{s[key][0]}/)" if s.get(key) else ""


def one_install(s):
    return f"curl -fsSL {RAW} | bash -s -- {s['repo']}"


# ---------------------------------------------------------------- 各仓库 README 里的三段

def block_head(s):
    return picture(f"banner/{s['repo']}", f"{s['name']}：{s['line']}", "100%")


def block_card(s):
    rows = [("什么时候用", s["use"])]
    other = "；".join(f"{when}，用{link(r)}" if r else when + "，不用写" for when, r in s["not"] if r != "skills")
    if any(r == "skills" for _, r in s["not"]):
        when = next(w for w, r in s["not"] if r == "skills")
        other += f"；{when}，去[总表]({HUB}#怎么选)里挑单独的"
    if other:
        rows.append(("什么时候用别的", other))
    if s["say"]:
        rows.append(("装好以后这样说", f"「{s['say']}」"))
    rows += [("要准备什么", s["need"]), ("什么电脑", s["platform"])]
    if s["stops"]:
        rows.append(("哪里要你点头", s["stops"]))
    films = " · ".join(x for x in (film(s), film(s, "film2")) if x)
    rows.append(("看视频", films or f"[B 站主页]({SPACE})"))
    out = ["| 一眼看懂 | |", "| --- | --- |"] + [f"| {a} | {b} |" for a, b in rows]
    if s["install"] in ("plugin", "git", "bundle"):
        out += ["", "装它，或者更新它（已经装过的会更新到最新，你自己的配置不会动）：", "", "```bash", one_install(s), "```"]
    out += ["", f"<sub>**{s['en']}.** {s['line_en']}. Needs: {s['need_en']}. Runs on: {s['platform_en']}.</sub>"]
    return "\n".join(out)


def block_foot(s):
    out = ["## 搭着用", ""] + [f"- {link(r, True)}：{t}" for r, t in s["pairs"]]
    if s["pairs"]:
        out.append("")
    else:
        out = []
    fam = "；".join(f"{g['name']} " + " · ".join(link(x["repo"]) if x is not s else x["name"] for x in SKILLS if x["group"] == g["key"]) for g in GROUPS)
    return "\n".join(out + [f"<sub>同系列：{fam}。拿不准用哪个，看[怎么选]({HUB}#怎么选)。</sub>"])


def put(text, name, body, where):
    """换掉标记之间的内容；第一次运行还没有标记，就插到 where 给出的位置。"""
    a, b = f"<!-- series:{name} 由 {ME}/skills 生成，请到那边改 -->", f"<!-- /series:{name} -->"
    new = f"{a}\n{body}\n{b}"
    pat = re.compile(rf"<!-- series:{name}[^>]*-->.*?{re.escape(b)}", re.S)
    if pat.search(text):
        return pat.sub(lambda _: new, text)
    i = where(text)
    return text[:i].rstrip("\n") + "\n\n" + new + "\n\n" + text[i:].lstrip("\n")


def sync_repo(folder, s):
    f = folder / "README.md"
    old = t = f.read_text("utf-8")
    t = put(t, "head", block_head(s), lambda x: x.index("\n", x.index("# ")) + 1)
    t = put(t, "card", block_card(s), lambda x: x.index("\n## ") + 1)
    def before_license(x):
        m = list(re.finditer(r"^## (许可|License)", x, re.M))
        return m[-1].start() if m else len(x)
    t = put(t, "foot", block_foot(s), before_license)
    if t != old:
        f.write_text(t.rstrip("\n") + "\n", "utf-8")
    return t != old


# ---------------------------------------------------------------- 本仓库

def readme():
    cards = []
    for g in GROUPS:
        xs = [s for s in SKILLS if s["group"] == g["key"]]
        cards += [f"### {g['name']}", "", '<p align="center">',
                  *[f'<a href="{GH}/{s["repo"]}">{picture(s["repo"], s["name"] + "：" + s["line"], 250)}</a>' for s in xs], "</p>", ""]
    choose = ["| 你想做的事 | 用这个 |", "| --- | --- |"] + [f"| {s['use']} | {link(s['repo'], True)} |" for s in SKILLS]
    needs = ["| 名字 | 什么电脑 | 要准备什么 | 哪里要你点头 | 视频 |", "| --- | --- | --- | --- | --- |"]
    needs += [f"| {link(s['repo'], True)} | {s['platform']} | {s['need']} | {s['stops'] or '无'} | {'[看](https://www.bilibili.com/video/' + s['film'][0] + '/)' if s.get('film') else ''} |" for s in SKILLS]
    plugins = " · ".join(f"`{s['repo']}`" for s in SKILLS if s["install"] in ("plugin", "bundle"))
    en = ["| Skill | What it does | Needs | Runs on |", "| --- | --- | --- | --- |"]
    en += [f"| [{s['en']}]({GH}/{s['repo']}) | {s['line_en']} | {s['need_en']} | {s['platform_en']} |" for s in SKILLS]
    return "\n".join([
        "# 做视频用的 skill", "",
        "**写稿、配音、画面、音乐、整片：十一个 skill，加一个双击就能玩的小机器人。都是我做片子时攒下来的。**", "",
        "给 Claude Code 这类 AI 编程助手用。装上以后不用记命令，用平常说话的方式叫它做事就行。", "",
        f"[怎么选](#怎么选) · [安装](#安装) · [English](#english) · [B 站]({SPACE}) · [代码画风图鉴]({GH}/awesome-code-animation)", "",
        *cards,
        "## 怎么选", "", *choose, "",
        "### 容易弄混的几对", "",
        f"- **{BY['kaikou']['name']}还是{BY['shaguokelong-qwen-tts']['name']}？** 都是克隆自己的声音。想双击安装、照网页点，用{link('shaguokelong-qwen-tts')}，Windows 也能跑。想让 AI 带着你录音、三个模型对比、每句挑四遍，用{link('kaikou')}，只支持 Apple 芯片的 Mac。",
        f"- **{BY['kazi']['name']}、{BY['taowa']['name']}还是{BY['juzu']['name']}？** 看题材和长度。任何题材的讲解动画用{link('kazi')}；讲的就是一个 skill、MCP 或插件，用{link('taowa')}；B 站十到二十分钟、有三维片场和主持人的，用{link('juzu')}。",
        f"- **{BY['qufeng-huanyou']['name']}还是{BY['dilixian-zuoqu']['name']}？** 手上有旋律，换各国风格，用{link('qufeng-huanyou')}；没有旋律，从真实地形里写一首，用{link('dilixian-zuoqu')}。",
        f"- **{BY['kazi']['name']}还是{BY['face-aligned-montage']['name']}？** 卡旁白的字，用{link('kazi')}；卡音乐的拍子，用{link('face-aligned-montage')}。", "",
        "### 搭着用", "",
        "```mermaid", "flowchart LR",
        "  A[人味<br/>改稿子] --> B[开口 / 声音克隆傻瓜包<br/>配音]", "  B --> C[卡字<br/>画面对上字]",
        "  D[真实感开关<br/>写实镜头] --> C", "  E[曲风环游 / 地理线作曲<br/>配乐] --> C", "  F[小卡<br/>主持人] --> G[剧组<br/>长视频一条龙]", "  A -.-> G", "```", "",
        "不想自己拼，直接用[剧组](https://github.com/syydaniel/juzu)或[套娃](https://github.com/syydaniel/taowa)，它们从写稿一路带到出片。", "",
        "## 安装", "",
        "最省事的办法：把这个仓库的地址发给你的 AI 助手，告诉它你想做什么，让它挑好装上。", "",
        "**用脚本装**，名字可以写一个或几个：", "", "```bash", f"curl -fsSL {RAW} | bash -s -- renwei kazi", "```", "",
        "装过的再跑一遍就是更新。只更新、不新装：", "", "```bash", f"curl -fsSL {RAW} | bash -s -- --update", "```", "",
        "脚本只往 `~/.claude/skills` 里放东西。已经在那里、又不是用 git 装的，或者你自己改过的，它会跳过并告诉你，不会覆盖。", "",
        f"**用 Claude Code 的插件市场装**，适合不用填配置的这几个：{plugins}。", "",
        "```text", f"/plugin marketplace add {ME}/skills", f"/plugin install kazi@{ME}", "```", "",
        "剧组、套娃和地理线作曲要在自己的文件夹里存配置，插件更新时会被清掉，所以只用脚本装。人味填了自己的禁用词和口头禅的话，也建议用脚本装。声音克隆傻瓜包和小卡下载下来双击就能用，看它们各自的说明。", "",
        "## 每个要准备什么", "", *needs, "",
        "克隆声音只能用你自己的，或者本人同意过的。", "",
        "## English", "",
        "Eleven skills for making videos with an AI coding agent such as Claude Code, covering script, voice, picture, music and full workflows, plus a small robot you can play with in the browser. The skills themselves are written in Chinese.", "",
        *en, "",
        "Install one or more by repository name, for example `kazi`:", "", "```bash", f"curl -fsSL {RAW} | bash -s -- kazi", "```", "",
        "## 这个仓库", "",
        "这里只放总表、安装脚本和插件市场，每个 skill 的代码在各自的仓库里。所有说明来自 [`data/skills.json`](data/skills.json)，改完运行 `python3 scripts/sync.py`。", "",
        "MIT。各 skill 的许可以它们自己的仓库为准。", ""])


def marketplace():
    plugins = []
    for s in SKILLS:
        if s["install"] not in ("plugin", "bundle"):
            continue
        p = {"name": s["repo"], "source": {"source": "github", "repo": f"{ME}/{s['repo']}"},
             "description": f"{s['name']}：{s['line']}。{s['line_en']}.", "homepage": f"{GH}/{s['repo']}", "category": s["group"]}
        if s["install"] == "plugin":
            p["skills"] = ["./"]  # SKILL.md 就在仓库根目录
        plugins.append(p)
    return json.dumps({"name": ME, "owner": {"name": ME}, "metadata": {"description": "做视频用的 skill：写稿、配音、画面、音乐和整条流程。Skills for making videos with Claude Code."},
                       "plugins": plugins}, ensure_ascii=False, indent=2) + "\n"


def installer():
    f = ROOT / "install.sh"
    names = "\n".join(f"{s['repo']}|{s['install']}|{s['name']}|{s['line']}" for s in SKILLS)
    return re.sub(r"^LIST='.*?'$", lambda _: f"LIST='\n{names}\n'", f.read_text("utf-8"), count=1, flags=re.S | re.M)


def main():
    out = {ROOT / "README.md": readme(), ROOT / ".claude-plugin" / "marketplace.json": marketplace(), ROOT / "install.sh": installer()}
    if "--check" in sys.argv:
        stale = [p.name for p, t in out.items() if p.read_text("utf-8") != t]
        sys.exit("要重新生成：" + "、".join(stale) if stale else 0)
    for p, t in out.items():
        p.write_text(t, "utf-8")
    if "--repos" in sys.argv:
        base = Path(sys.argv[sys.argv.index("--repos") + 1])
        for s in SKILLS:
            if (base / s["repo"] / "README.md").exists():
                print(s["repo"], "已更新" if sync_repo(base / s["repo"], s) else "没有变化")


if __name__ == "__main__":
    main()
