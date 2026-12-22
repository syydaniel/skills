#!/usr/bin/env bash
# 把 skill 装到 ~/.claude/skills，或者更新已经装好的。
#   install.sh renwei kazi     装这两个（装过的就更新）
#   install.sh --all           全部装上
#   install.sh --update        只更新已经装好的
#   install.sh                 列出名单
# 换个地方装：SKILLS_DIR=别的目录 install.sh kazi
# 只新建文件夹和做 git pull --ff-only；不是 git 装的、或者你改过的，一律跳过，不覆盖。
set -u

LIST='
renwei|plugin|人味|把口播稿里的 AI 腔改掉
kaikou|plugin|开口|用自己的克隆声音配旁白
shaguokelong-qwen-tts|app|声音克隆傻瓜包|双击安装，在网页里克隆自己的声音
kazi|plugin|卡字|旁白念到哪个字，动画就动到哪
zhenshi-kaiguan|plugin|真实感开关|用代码渲染写实的 3D 画面
face-aligned-montage|bundle|人脸对齐快剪|几百张脸按节拍剪，眼睛位置不动
sichongzou|git|四重奏|给没有声音的画面配上四层声音
qufeng-huanyou|plugin|曲风环游|一段旋律，改成八个国家的版本
dilixian-zuoqu|git|地理线作曲|把一条纬线上的海拔写成曲子
taowa|git|套娃|做一条视频，介绍某个 AI skill
juzu|git|剧组|做 B 站十几分钟的长视频
duihua-bian-jineng|plugin|对话变技能|把改过很多遍的对话存成 skill
xiaoka|demo|小卡|three.js 做的小机器人，可以打开玩
'

DEST="${SKILLS_DIR:-$HOME/.claude/skills}"
SRC="${SKILLS_SRC:-$HOME/.claude/skill-sources}"
BASE="${SKILLS_GIT:-https://github.com/syydaniel}"
ok=0; skipped=0; failed=0; seen=' '

row()   { printf '%s\n' "$LIST" | awk -F'|' -v n="$1" '$1==n'; }
field() { row "$1" | cut -d'|' -f"$2"; }
say()   { printf '%s\n' "$*"; }

show_list() {
  say '可以装的：'
  printf '%s\n' "$LIST" | while IFS='|' read -r repo kind name line; do
    [ -n "$repo" ] && [ "$kind" != demo ] && printf '  %-24s %s：%s\n' "$repo" "$name" "$line"
  done
  say ''
  say '用法：install.sh 名字 [名字 …] | --all | --update'
}

# 克隆或更新一个仓库。返回 0 成功，1 失败，2 跳过
fetch() {
  local repo="$1" dir="$2" got
  if [ ! -e "$dir" ] && [ ! -L "$dir" ]; then
    mkdir -p "$(dirname "$dir")"
    git clone --quiet --depth 1 "$BASE/$repo" "$dir" || return 1
    say "  装好了 $dir"; return 0
  fi
  if [ ! -d "$dir/.git" ]; then
    say "  跳过：$dir 已经存在，但不是用 git 装的，没有动它。想换成最新版，先把它改个名字再装。"; return 2
  fi
  got="$(git -C "$dir" remote get-url origin 2>/dev/null)"
  case "$got" in *"/$repo"|*"/$repo.git") ;; *) say "  跳过：$dir 来自别的地方（$got），没有动它。"; return 2;; esac
  if [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
    say "  跳过：$dir 里有你自己改过的文件，没有动它。"; return 2
  fi
  local before after
  before="$(git -C "$dir" rev-parse HEAD)"
  git -C "$dir" pull --quiet --ff-only || return 1
  after="$(git -C "$dir" rev-parse HEAD)"
  [ "$before" = "$after" ] && say '  已经是最新' || say '  已更新'
}

# 一个仓库里带几个 skill 的：仓库放在 skill-sources，再把里面的每个 skill 链接过来
link_bundle() {
  local repo="$1" d name
  for d in "$SRC/$repo"/skills/*/; do
    d="${d%/}"; name="$(basename "$d")"
    if [ -L "$DEST/$name" ] && [ "$(readlink "$DEST/$name")" = "$d" ]; then continue; fi
    if [ -e "$DEST/$name" ] || [ -L "$DEST/$name" ]; then say "  跳过：$DEST/$name 已经存在，没有动它。"; continue; fi
    mkdir -p "$DEST"; ln -s "$d" "$DEST/$name" && say "  链接了 $DEST/$name"
  done
}

install_one() {
  local repo="$1" kind rc
  case "$seen" in *" $repo "*) return;; esac
  seen="$seen$repo "
  kind="$(field "$repo" 2)"
  if [ -z "$kind" ]; then say "没有叫 $repo 的，不带名字运行可以看名单。"; failed=$((failed+1)); return; fi
  if [ "$kind" = demo ]; then say "$(field "$repo" 3)不是 skill，下载下来双击就能玩：$BASE/$repo"; skipped=$((skipped+1)); return; fi
  [ "$repo" = dilixian-zuoqu ] && install_one qufeng-huanyou   # 地理线作曲要用它的音阶和乐器
  say "$(field "$repo" 3)（$repo）"
  if [ "$kind" = bundle ]; then fetch "$repo" "$SRC/$repo"; rc=$?; [ $rc -ne 1 ] && [ -d "$SRC/$repo/skills" ] && link_bundle "$repo"
  else fetch "$repo" "$DEST/$repo"; rc=$?; fi
  case $rc in 0) ok=$((ok+1));; 2) skipped=$((skipped+1));; *) say '  没成功，检查一下网络再试。'; failed=$((failed+1));; esac
  if [ $rc -eq 0 ] && [ -f "$DEST/$repo/config.example.json" ] && [ ! -f "$DEST/$repo/config.json" ]; then
    say "  要填配置：把 config.example.json 复制成 config.json 再改，或者让 AI 助手帮你填。"
  fi
}

main() {
  command -v git >/dev/null 2>&1 || { say '需要先装 git。'; exit 1; }
  [ $# -eq 0 ] && { show_list; exit 0; }
  local names='' a
  for a in "$@"; do
    case "$a" in
      -h|--help|--list) show_list; exit 0;;
      --all) names="$names $(printf '%s\n' "$LIST" | awk -F'|' 'NF>1 && $2!="demo"{print $1}' | tr '\n' ' ')";;
      --update)
        for repo in $(printf '%s\n' "$LIST" | awk -F'|' 'NF>1{print $1}'); do
          if [ -d "$DEST/$repo/.git" ] || [ -d "$SRC/$repo/.git" ]; then names="$names $repo"; fi
        done
        [ -z "$names" ] && { say "$DEST 里还没有用 git 装的 skill。"; exit 0; };;
      -*) say "不认识 $a"; show_list; exit 1;;
      *) names="$names ${a%/}";;
    esac
  done
  for a in $names; do install_one "$a"; done
  say ''
  say "完成：$ok 个装好或更新，$skipped 个跳过，$failed 个没成功。重新打开 Claude Code 就能用。"
  [ "$failed" -eq 0 ]
}

main "$@"
