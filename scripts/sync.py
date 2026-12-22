#!/usr/bin/env python3
"""从 data/skills.json 生成这个仓库的说明、插件市场和安装名单，并同步各 skill 仓库 README 里的共用部分。

    python3 scripts/sync.py                 # 更新本仓库
    python3 scripts/sync.py --check         # 只检查是不是最新（CI 用）
    python3 scripts/sync.py --repos ../     # 顺带更新 ../<仓库>/README.md 里 series 标记之间的内容

各仓库 README 里有两段由它维护，标记之外的内容一个字都不动：
    series:head   标题下面的横幅（skills.json 里 others 列的项目也有）
    series:foot   许可之前的视频和总表链接
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = json.loads((ROOT / "data" / "skills.json").read_text("utf-8"))
SKILLS, GROUPS, OTHERS = D["skills"], D["groups"], D["others"]
BY = {s["repo"]: s for s in SKILLS}
ME = "syydaniel"
GH = f"https://github.com/{ME}"
ART = f"https://raw.githubusercontent.com/{ME}/{ME}/main/assets"
HUB = f"{GH}/skills"
SPACE = "https://space.bilibili.com/437321627"
RAW = f"https://raw.githubusercontent.com/{ME}/skills/main/install.sh"
EXTRA = {"awesome-code-animation": "代码画风图鉴", **{o["repo"]: o["name"] for o in OTHERS}}


def link(repo, bold=False):
    name = BY[repo]["name"] if repo in BY else EXTRA[repo]
    t = f"[{name}]({GH}/{repo})"
    return f"**{t}**" if bold else t


def picture(path, alt, width):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{ART}/{path}-dark.svg">'
            f'<img src="{ART}/{path}-light.svg" width="{width}" alt="{alt}"></picture>')


def film(s, key="film"):
    return f"[{s[key][1]}](https://www.bilibili.com/video/{s[key][0]}/)" if s.get(key) else ""


# ---------------------------------------------------------------- 各仓库 README 里的两段

def block_head(s):
    return picture(f"banner/{s['repo']}", f"{s['name']}：{s['line']}", "100%")


def block_foot(s):
    films = "、".join(x for x in (film(s), film(s, "film2")) if x)
    out = [f"讲它的视频在 B 站：{films}。", ""] if films else []
    out.append(f"我做视频用的其他 skill 都放在[这里]({HUB})。")
    if not (ROOT.parent / s["repo"] / "README.en.md").exists() and s["repo"] not in ("face-aligned-montage", "zhenshi-kaiguan"):
        out += ["", f"<sub>In English: {s['line_en'][0].lower() + s['line_en'][1:]}. The docs are in Chinese.</sub>"]
    return "\n".join(out)


def put(text, name, body, where):
    """换掉标记之间的内容；第一次运行还没有标记，就插到 where 给出的位置。"""
    a, b = f"<!-- series:{name} 由 {ME}/skills 生成，请到那边改 -->", f"<!-- /series:{name} -->"
    new = f"{a}\n{body}\n{b}"
    pat = re.compile(rf"<!-- series:{name}[^>]*-->.*?{re.escape(b)}", re.S)
    if pat.search(text):
        return pat.sub(lambda _: new, text)
    i = where(text)
    return text[:i].rstrip("\n") + "\n\n" + new + "\n\n" + text[i:].lstrip("\n")


def sync_repo(folder, s, foot=True, name="README.md"):
    f = folder / name
    old = t = f.read_text("utf-8")
    t = put(t, "head", block_head(s), lambda x: x.index("\n", x.index("# ")) + 1)
    def before_license(x):
        m = list(re.finditer(r"^## (许可|License)", x, re.M))
        return m[-1].start() if m else len(x)
    if foot:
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
    choose = ["| 你想做什么 | 用哪个 |", "| --- | --- |"] + [f"| {s['use']} | {link(s['repo'])} |" for s in SKILLS]
    needs = ["| 名字 | 电脑 | 要准备什么 | 视频 |", "| --- | --- | --- | --- |"]
    needs += [f"| {link(s['repo'])} | {s['platform']} | {s['need']} | {'[看](https://www.bilibili.com/video/' + s['film'][0] + '/)' if s.get('film') else ''} |" for s in SKILLS]
    plugins = "、".join(f"`{s['repo']}`" for s in SKILLS if s["install"] in ("plugin", "bundle"))
    en = [f"- [{s['en']}]({GH}/{s['repo']}): {s['line_en'][0].lower() + s['line_en'][1:]}" for s in SKILLS]
    return "\n".join([
        "# 做视频用的 skill", "", picture("banner/skills", "做视频用的 skill：一共十二个，挑一个装上就能用", "100%"), "",
        "这几个月我一直在用代码做视频。每试出来一个好用的办法，就顺手把它写成 skill，免得下次又从头教一遍，做着做着就攒了十二个。", "",
        "有的只管一件小事，比如改稿子，有的能从写稿一路做到出片。", "",
        "用起来都一样，装进 Claude Code，然后跟它说人话就行。", "",
        f"[怎么选](#怎么选) · [安装](#安装) · [English](#english) · [B 站]({SPACE}) · [代码画风图鉴]({GH}/awesome-code-animation)", "",
        *cards,
        "## 怎么选", "", *choose, "",
        f"有几个看着差不多：{link('kaikou')}和{link('shaguokelong-qwen-tts')}都是克隆声音的，不想折腾就用傻瓜包，愿意花时间慢慢磨就用开口。{link('kazi')}什么题材都能做，{link('taowa')}只讲 skill 和插件，十分钟以上的 B 站长视频我自己用的是{link('juzu')}。剧组里带了一套配声音的办法，画面是别处做的，就单独用{link('sichongzou')}。", "",
        "我平时是接着用的，人味改稿子，开口配音，卡字做画面。", "",
        "## 安装", "",
        "把这个仓库的地址发给你的 AI 助手，说一下你想做什么，让它帮你装就可以。", "",
        "如果想自己装，在终端里跑下面这行，后面的名字可以换成别的，也可以写好几个：", "", "```bash", f"curl -fsSL {RAW} | bash -s -- renwei kazi", "```", "",
        "以后想更新，把最后换成 `--update` 再跑一遍：", "", "```bash", f"curl -fsSL {RAW} | bash -s -- --update", "```", "",
        "东西都装在 `~/.claude/skills` 里，人脸对齐快剪的素材脚本多一些，会另外放一份在 `~/.claude/skill-sources`。你自己改过的它会跳过去并且告诉你，不会覆盖掉。", "",
        f"Claude Code 的插件市场也可以装，不过只有这几个：{plugins}。", "",
        "```text", f"/plugin marketplace add {ME}/skills", f"/plugin install kazi@{ME}", "```", "",
        "剧组、套娃、四重奏和地理线作曲没有放进去，因为它们要在自己的文件夹里存配置，插件一更新就被清掉了。声音克隆傻瓜包下载下来双击就能用。", "",
        "## 要准备什么", "", *needs, "",
        "克隆声音请只用你自己的，或者本人同意过的。", "",
        "## English", "",
        "These are the skills I wrote while making videos. They work with AI coding agents such as Claude Code, and the instructions inside are in Chinese.", "",
        *en, "",
        "To install one, run this with its repository name at the end:", "", "```bash", f"curl -fsSL {RAW} | bash -s -- kazi", "```", "",
        "## 还有一些能玩的", "",
        f"{link('xiaoka')}是我视频里那个小机器人，下载下来双击就能逗它玩。{link('tuotuo')}和{link('tangdou')}养在 Mac 桌面上，{link('biecuewo')}是个手机小游戏。其他的都在[我的主页]({GH})。", "",
        "## 关于这个仓库", "",
        "这里只有总表、安装脚本和插件市场，每个 skill 的代码在它自己的仓库里。这一页是用 `python3 scripts/sync.py` 从 [`data/skills.json`](data/skills.json) 生成的，要改就改那边。", "",
        "MIT，各个 skill 的许可以它们自己的仓库为准。", ""])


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
    names = "\n".join(f"{s['repo']}|{s['install']}|{s['name']}|{s['line']}" for s in [*SKILLS, *(o for o in OTHERS if o.get("install"))])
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
        for o in OTHERS:
            for name in ("README.md", "README.en.md"):
                if o["repo"] != "skills" and (base / o["repo"] / name).exists():
                    print(o["repo"], name, "已更新" if sync_repo(base / o["repo"], o, foot=bool(o.get("line_en")), name=name) else "没有变化")


if __name__ == "__main__":
    main()
