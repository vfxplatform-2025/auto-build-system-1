#!/bin/bash
# Auto Build System 설치 스크립트

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INSTALL_DIR="/core/Linux/APPZ/packages/auto-build-system/1.0.0"

echo "🛠️  Installing Auto Build System v1.0.0..."

# 설치 디렉토리 생성
mkdir -p "$INSTALL_DIR/bin"
mkdir -p "$INSTALL_DIR/lib/python"

# 실행 파일들 복사 및 실행 권한 설정
cp "$SCRIPT_DIR/monitor_build.sh" "$INSTALL_DIR/bin/"
cp "$SCRIPT_DIR/build_analyzer.py" "$INSTALL_DIR/bin/"
cp "$SCRIPT_DIR/claude_build_assistant.py" "$INSTALL_DIR/bin/"
cp "$SCRIPT_DIR/package.py" "$INSTALL_DIR/"

chmod +x "$INSTALL_DIR/bin/monitor_build.sh"
chmod +x "$INSTALL_DIR/bin/build_analyzer.py"
chmod +x "$INSTALL_DIR/bin/claude_build_assistant.py"

echo "✅ Auto Build System installed to: $INSTALL_DIR"
echo ""
echo "📋 사용법:"
echo "  rez-env auto-build-system-1.0.0 -- monitor_build.sh \"your-build-command\""
echo "  또는"
echo "  export PATH=\"$INSTALL_DIR/bin:\$PATH\""
echo "  monitor_build.sh \"your-build-command\""
echo ""
echo "💡 Claude와 함께 사용하려면:"
echo "  claude_build_assistant.py your-build.log"