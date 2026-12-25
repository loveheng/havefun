#!/bin/sh
# toolbox-script
# format: v1
# name: post-check
# summary: posts/ 成稿与预览机械校验：成稿头四行/预览头七行/来源与模板路径/占位符/索引格式与断链，委托 docs-word-scan 字词
# trigger: manual
# platform: unix
# self-test: --self-test
# cat: docs

set -u

JSON=0
SELF_TEST=0
POSTS=""
ROOT=""
ISSUES=""
N=0

usage() {
  cat <<'EOF'
post-check — posts/ 成稿与预览机械校验

用法: post-check.sh [--dir <posts目录>] [--json|--self-test|--help]

默认扫描当前 git 仓库根的 posts/；--dir 指定其他 posts 目录（self-test 用）。
--dir 指定时，仓库根取该目录的上一级，用于解析来源与模板路径。

检查面:
  ① 每个 <epic>/ 含 底稿.md 且至少六个平台目录之一；平台目录名合法
  ② 每个平台目录含 成稿.md；头四行完整（来源/平台/更新/模板），来源底稿与模板文件存在
  ③ 预览/ 下每个文件命名 NN-YYYYMMDD-模板名.md，头七行完整
     （类型/序号/来源/平台/时间/模板/状态），序号与文件名一致，来源与模板存在
  ④ 成稿与预览均不残留 {{...}} 占位符
  ⑤ posts/README.md 分组标题格式、链接目标存在、日期倒序、epic 目录双向覆盖
  ⑥ 委托 docs-word-scan 扫 posts/ 字词

--json 执行完整校验但只输出一行契约结论；裸跑列出逐条问题与 remedy。
退出码: 0=通过 / 1=检查未通过 / 2=自身故障
EOF
}

add_issue() {
  N=$((N + 1))
  ISSUES="${ISSUES}${1}\n"
}

self_test() {
  td=$(mktemp -d) || return 2
  mkdir -p "$td/posts/ok/weibo/预览" "$td/docs/templates/weibo"
  printf '# 底稿\n' > "$td/posts/ok/底稿.md"
  printf '# 模板\n' > "$td/docs/templates/weibo/default.md"
  printf '来源：posts/ok/底稿.md\n平台：微博\n更新：2026-12-08\n模板：docs/templates/weibo/default.md\n\n正文：测试内容\n' > "$td/posts/ok/weibo/成稿.md"
  printf '类型：预览\n序号：01\n来源：posts/ok/底稿.md\n平台：微博\n时间：2026-12-08\n模板：docs/templates/weibo/default.md\n状态：采用\n\n正文：测试内容\n' > "$td/posts/ok/weibo/预览/01-20261208-default.md"
  printf '# 发帖稿索引\n\n## 观点分组\n\n### 2026-12-08-测试（ok）\n\n- 底稿：[底稿](ok/底稿.md) — 底稿\n- 平台成稿：\n  - 微博：[微博](ok/weibo/成稿.md) — 短文案\n- 发布：待发布\n' > "$td/posts/README.md"

  fail=0
  good=$("$0" --dir "$td/posts" 2>&1)
  printf '%s' "$good" | grep -q '^OK:' || { echo "self-test: 好样本未通过（金丝雀误报）"; fail=1; }

  printf '来源：posts/ok/缺失.md\n平台：微博\n更新：2026-12-08\n\n正文：{{待填}}\n' > "$td/posts/ok/weibo/成稿.md"
  printf '类型：预览\n序号：01\n来源：posts/ok/底稿.md\n平台：微博\n时间：2026-12-08\n模板：docs/templates/weibo/nope.md\n\n正文：测试内容\n' > "$td/posts/ok/weibo/预览/01-20261208-default.md"
  sed -i 's|ok/weibo/成稿.md|ok/nope.md|' "$td/posts/README.md"
  bad=$("$0" --dir "$td/posts" 2>&1)
  printf '%s' "$bad" | grep -q '^OK:' && { echo "self-test: 坏样本未被拦截"; fail=1; }
  for key in '缺 模板：' '占位符' '来源底稿不存在' '链接目标不存在' '缺 状态：' '模板不存在'; do
    printf '%s' "$bad" | grep -q "$key" || { echo "self-test: 未抓到 $key"; fail=1; }
  done

  rm -rf "$td"
  [ "$fail" -eq 0 ] || return 1
  echo "self-test: 通过（好样本通过；缺模板行/占位符/来源缺失/断链/缺状态/模板不存在均被抓到）"
  return 0
}

while [ $# -gt 0 ]; do
  case "$1" in
    --dir) POSTS="$2"; shift 2 ;;
    --json) JSON=1; shift ;;
    --self-test) SELF_TEST=1; shift ;;
    --help|-h) usage; exit 0 ;;
    *) echo "未知参数: $1" >&2; usage >&2; exit 2 ;;
  esac
done

if [ "$SELF_TEST" -eq 1 ]; then
  self_test
  exit $?
fi

if [ -z "$POSTS" ]; then
  r=$(git rev-parse --show-toplevel 2>/dev/null || true)
  [ -n "$r" ] || { echo "[remedy] 未定位到 git 仓库根，请用 --dir 指定 posts 目录" >&2; exit 2; }
  POSTS="$r/posts"
  ROOT="$r"
else
  ROOT=$(dirname "$POSTS")
fi
[ -d "$POSTS" ] || { echo "[remedy] posts 目录不存在: $POSTS" >&2; exit 2; }

for d in "$POSTS"/*; do
  [ -d "$d" ] || continue
  b=$(basename "$d")
  [ -f "$d/底稿.md" ] || add_issue "$b/: 缺 底稿.md"
  found=0
  for pd in "$d"/*; do
    [ -d "$pd" ] || continue
    p=$(basename "$pd")
    case "$p" in
      xiaohongshu|douyin|wechat-official-account|weibo|zhihu|wechat-moments) ;;
      *) add_issue "$b/$p/: 平台目录名非法（应为六个平台目录名之一）"; continue ;;
    esac
    found=1

    f="$pd/成稿.md"
    if [ ! -f "$f" ]; then
      add_issue "$b/$p/: 缺 成稿.md"
    else
      l1=$(sed -n '1p' "$f")
      l2=$(sed -n '2p' "$f")
      l3=$(sed -n '3p' "$f")
      l4=$(sed -n '4p' "$f")
      printf '%s' "$l1" | grep -q '^来源：.' || add_issue "$b/$p/成稿.md: 第1行缺 来源："
      printf '%s' "$l2" | grep -q '^平台：.' || add_issue "$b/$p/成稿.md: 第2行缺 平台："
      printf '%s' "$l3" | grep -q '^更新：[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$' || add_issue "$b/$p/成稿.md: 第3行 更新 格式应为 YYYY-MM-DD"
      printf '%s' "$l4" | grep -q '^模板：.' || add_issue "$b/$p/成稿.md: 第4行缺 模板："

      src=${l1#来源：}
      if [ -n "$src" ] && [ ! -f "$ROOT/$src" ] && [ ! -f "$POSTS/$src" ]; then
        add_issue "$b/$p/成稿.md: 来源底稿不存在: $src"
      fi
      tpl=${l4#模板：}
      if [ -n "$tpl" ] && [ ! -f "$ROOT/$tpl" ]; then
        add_issue "$b/$p/成稿.md: 模板文件不存在: $tpl"
      fi
      if grep -q '{{[^}]*}}' "$f"; then
        add_issue "$b/$p/成稿.md: 残留 {{...}} 占位符"
      fi
    fi

    for pf in "$pd/预览"/*.md; do
      [ -f "$pf" ] || continue
      fn=$(basename "$pf" .md)
      printf '%s' "$fn" | grep -qE '^[0-9][0-9]-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]-.+$' \
        || add_issue "$b/$p/预览/$fn.md: 文件名应为 NN-YYYYMMDD-模板名.md"

      v1=$(sed -n '1p' "$pf")
      v2=$(sed -n '2p' "$pf")
      v3=$(sed -n '3p' "$pf")
      v4=$(sed -n '4p' "$pf")
      v5=$(sed -n '5p' "$pf")
      v6=$(sed -n '6p' "$pf")
      v7=$(sed -n '7p' "$pf")
      printf '%s' "$v1" | grep -q '^类型：预览$' || add_issue "$b/$p/预览/$fn.md: 第1行缺 类型：预览"
      printf '%s' "$v2" | grep -q '^序号：[0-9][0-9]$' || add_issue "$b/$p/预览/$fn.md: 第2行 序号 格式应为 NN"
      printf '%s' "$v3" | grep -q '^来源：.' || add_issue "$b/$p/预览/$fn.md: 第3行缺 来源："
      printf '%s' "$v4" | grep -q '^平台：.' || add_issue "$b/$p/预览/$fn.md: 第4行缺 平台："
      printf '%s' "$v5" | grep -q '^时间：[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]$' || add_issue "$b/$p/预览/$fn.md: 第5行 时间 格式应为 YYYY-MM-DD"
      printf '%s' "$v6" | grep -q '^模板：.' || add_issue "$b/$p/预览/$fn.md: 第6行缺 模板："
      printf '%s' "$v7" | grep -q '^状态：.' || add_issue "$b/$p/预览/$fn.md: 第7行缺 状态："

      seq=${v2#序号：}
      case "$fn" in
        "$seq"-*) ;;
        *) add_issue "$b/$p/预览/$fn.md: 序号与文件名前缀不一致（头=$seq）" ;;
      esac

      vsrc=${v3#来源：}
      if [ -n "$vsrc" ] && [ ! -f "$ROOT/$vsrc" ] && [ ! -f "$POSTS/$vsrc" ]; then
        add_issue "$b/$p/预览/$fn.md: 来源底稿不存在: $vsrc"
      fi
      vtpl=${v6#模板：}
      if [ -n "$vtpl" ] && [ ! -f "$ROOT/$vtpl" ]; then
        add_issue "$b/$p/预览/$fn.md: 模板不存在: $vtpl"
      fi
      if grep -q '{{[^}]*}}' "$pf"; then
        add_issue "$b/$p/预览/$fn.md: 残留 {{...}} 占位符"
      fi
    done
  done
  [ "$found" -eq 1 ] || add_issue "$b/: 无任何平台目录"
done

README="$POSTS/README.md"
if [ ! -f "$README" ]; then
  add_issue "README.md 不存在"
else
  while IFS= read -r h; do
    [ -z "$h" ] && continue
    printf '%s' "$h" | grep -qE '^### [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]-.*（[^）]+）$' \
      || add_issue "README: 分组标题格式错误: $h"
  done <<EOF
$(grep '^### ' "$README" 2>/dev/null || true)
EOF

  for link in $(grep -oE '\]\([^)]*\)' "$README" 2>/dev/null | sed -E 's/^\]\((.*)\)$/\1/' | sort -u); do
    case "$link" in *://*) continue ;; esac
    [ -e "$POSTS/$link" ] || add_issue "README: 链接目标不存在: $link"
  done

  for d in "$POSTS"/*; do
    [ -d "$d" ] || continue
    b=$(basename "$d")
    grep -q "($b/" "$README" || add_issue "README: 未登记 epic 目录 $b"
  done

  unordered=$(grep -oE '^### [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' "$README" \
    | awk '{print $2}' | awk 'NR>1 && $0 > prev {print $0 " 晚于 " prev} {prev=$0}')
  [ -z "$unordered" ] || add_issue "README: 分组未按日期倒序 — $(printf '%s' "$unordered" | tr '\n' ';')"
fi

HERE=$(cd "$(dirname "$0")" && pwd)
WS="$HERE/docs-word-scan.sh"
if [ ! -f "$WS" ]; then
  r=$(git rev-parse --show-toplevel 2>/dev/null || true)
  if [ -n "$r" ] && [ -f "$r/scripts/agent-tools/docs-word-scan.sh" ]; then
    WS="$r/scripts/agent-tools/docs-word-scan.sh"
  fi
fi
if [ ! -f "$WS" ]; then
  echo "[remedy] docs-word-scan.sh 未找到（同目录及仓库 scripts/agent-tools/ 均无）" >&2
  exit 2
fi
"$WS" --dir "$POSTS" --json >/dev/null 2>&1
rc=$?
[ "$rc" -eq 0 ] || add_issue "posts/ 字词扫描未通过（跑 toolbox run docs-word-scan --dir posts 看明细）"

if [ "$N" -gt 0 ]; then
  if [ "$JSON" -eq 1 ]; then
    printf '{"status":"FAIL","severity":"warn","message":"posts 成稿与预览校验未通过：%s 项问题","remedy":"裸跑 post-check 查看逐条明细"}\n' "$N"
  else
    printf '%b' "$ISSUES"
    echo "[remedy] 按上面明细修复；字词明细跑 toolbox run docs-word-scan --dir posts"
  fi
  exit 1
fi

if [ "$JSON" -eq 1 ]; then
  printf '{"status":"OK","severity":"info","message":"posts 成稿与预览校验通过（成稿头四行/预览头七行/来源与模板/占位符/索引/字词）"}\n'
else
  echo "OK: posts 成稿与预览校验通过"
fi
exit 0
