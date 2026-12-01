#!/usr/bin/env bash
# 把技能装进本机的 pi 和 codex。pi 读 ~/.agents/skills，codex 读 ~/.codex/skills，
# 两处都放一份软链，改仓库后不用重装。
#
#   ./install.sh            # 软链（默认）
#   ./install.sh --copy     # 复制文件，适合不支持软链的环境
#   ./install.sh --uninstall
set -euo pipefail

SKILL_NAME="natural-writing-zh"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="${REPO_DIR}/skills/${SKILL_NAME}"
MODE="link"

case "${1:-}" in
  --copy) MODE="copy" ;;
  --uninstall) MODE="uninstall" ;;
  "") ;;
  *) echo "用法: $0 [--copy|--uninstall]" >&2; exit 2 ;;
esac

[ -f "${SKILL_SRC}/SKILL.md" ] || { echo "找不到 ${SKILL_SRC}/SKILL.md" >&2; exit 1; }

install_into() {
  local parent="$1" target="$1/${SKILL_NAME}"
  mkdir -p "${parent}"
  rm -rf "${target}"
  case "${MODE}" in
    link) ln -s "${SKILL_SRC}" "${target}"; echo "已软链 ${target} -> ${SKILL_SRC}" ;;
    copy) cp -R "${SKILL_SRC}" "${target}"; echo "已复制到 ${target}" ;;
    uninstall) echo "已删除 ${target}" ;;
  esac
}

install_into "${HOME}/.agents/skills"
if [ -d "${HOME}/.codex" ]; then
  install_into "${HOME}/.codex/skills"
else
  echo "跳过 ~/.codex/skills：这台机器没装 codex"
fi

if [ "${MODE}" != "uninstall" ]; then
  echo
  echo "pi 和 codex 都从各自的 skills 目录读技能。重新开会话生效，pi 里先 /reload。"
fi
