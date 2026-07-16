#!/usr/bin/env bash
# WSL 一键安装脚本 — 在 WSL Ubuntu 中设置 D4J（不含 LLM，LLM 跑在 Windows）
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()  { echo -e "${CYAN}[INFO]${NC} $1"; }
ok()    { echo -e "${GREEN}[OK]${NC} $1"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $1"; }
fail()  { echo -e "${RED}[FAIL]${NC} $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAMEWORK_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
D4J_SRC="$FRAMEWORK_DIR/Defects4J/defects4j"
D4J_TARGET="/opt/defects4j"

echo "============================================"
echo "  AID-D4J WSL 环境安装（仅 D4J）"
echo "============================================"
echo "  Framework:  $FRAMEWORK_DIR"
echo "  D4J 源:     $D4J_SRC"
echo "  D4J 目标:   $D4J_TARGET"
echo "============================================"

# ---- 1. 系统依赖 ----
info ">>> 安装系统依赖 (JDK 11, git, svn, perl, python3, unzip, dos2unix) ..."
sudo apt-get update -y
sudo apt-get install -y openjdk-11-jdk git subversion perl curl unzip dos2unix \
    cpanminus make gcc python3
ok "系统依赖已安装"

java -version 2>&1 | head -1
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64

# ---- 2. Perl 模块 ----
info ">>> 安装 Perl 模块 (String::Interpolate, DBI, DBD::SQLite) ..."
sudo cpanm -n String::Interpolate DBI DBD::SQLite 2>&1 | tail -3
ok "Perl 模块已安装"

# ---- 3. 复制 D4J 到 Linux 原生路径 ----
if [ ! -f "$D4J_TARGET/.aid_setup" ]; then
    info ">>> 复制 D4J 到 $D4J_TARGET ..."
    sudo rm -rf "$D4J_TARGET"
    sudo mkdir -p "$D4J_TARGET"

    cd "$D4J_SRC"
    sudo tar --exclude=.git --exclude='*.zip' -cf - . | \
        sudo tar -C "$D4J_TARGET" -xf -
    ok "D4J 复制完成"

    # 修行尾
    info ">>> 转义行尾 (CRLF → LF) ..."
    sudo find "$D4J_TARGET/framework/bin" -type f -exec dos2unix -q {} \; 2>/dev/null || true
    sudo find "$D4J_TARGET/framework/projects" -type f \( -name "*.diff" -o -name "*.patch" \) -exec dos2unix -q {} \; 2>/dev/null || true
    ok "行尾已修复"

    # ---- 4. 运行 D4J init ----
    info ">>> 运行 D4J init.sh ..."
    cd "$D4J_TARGET"
    sudo bash init.sh 2>&1 | tail -20 || warn "init.sh 有警告，继续 ..."

    sudo touch "$D4J_TARGET/.aid_setup"
    ok "D4J 初始化完成"
else
    info ">>> D4J 已就绪于 $D4J_TARGET（跳过安装）"
fi

# ---- 5. 创建临时目录 ----
sudo mkdir -p /tmp/d4j_projects
sudo chmod 777 /tmp/d4j_projects
ok "临时目录 /tmp/d4j_projects 已创建"

# ---- 6. 环境变量 ----
sudo tee /etc/profile.d/d4j.sh > /dev/null <<'EOF'
export D4J_HOME=/opt/defects4j
export PATH="$D4J_HOME/framework/bin:$PATH"
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
EOF
source /etc/profile.d/d4j.sh
ok "环境变量已设置"

# ---- 7. 验证 ----
echo ""
echo "============================================"
echo -e "  ${GREEN}✓ WSL D4J 安装完成${NC}"
echo "============================================"
echo ""
echo "  D4J: $D4J_TARGET ($(cd $D4J_TARGET && git describe --tags 2>/dev/null || echo 'N/A'))"
echo ""

# 验证 defects4j CLI
info ">>> 验证 defects4j CLI ..."
perl "$D4J_TARGET/framework/bin/defects4j" info -p Lang 2>&1 | head -5 && ok "defects4j CLI 正常" || warn "defects4j CLI 异常"

echo ""
echo "  Windows 运行:"
echo "    cd $FRAMEWORK_DIR"
echo '    set D4J_USE_WSL=true'
echo "    python -m aid_reproduce_d4j.main --bug lang_14 --k 2"
echo ""
echo "  或单次:"
echo "    python -m aid_reproduce_d4j.main --bug lang_14 --k 2"
echo '    (设环境变量 D4J_USE_WSL=true)'
echo ""
