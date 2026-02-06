#!/bin/bash
# Auto Build Monitoring System v1.0.0
# 빌드 진행 상황을 실시간으로 모니터링하고 로그를 분석하는 시스템

set -e

# 컬러 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

# 글로벌 변수
BUILD_START_TIME=""
LOG_FILE=""
ERROR_COUNT=0
WARNING_COUNT=0
BUILD_STAGE=""
TOTAL_STAGES=0
CURRENT_STAGE=0

# 도움말 함수
show_help() {
    echo "🛠️  Auto Build Monitoring System v1.0.0"
    echo ""
    echo "사용법:"
    echo "  $0 [옵션] <빌드명령어>"
    echo ""
    echo "옵션:"
    echo "  -l, --log-file FILE    로그 파일 경로 지정 (기본: auto-build-YYYYMMDD-HHMMSS.log)"
    echo "  -s, --stages N         총 빌드 단계 수 지정"
    echo "  -t, --timeout SEC      빌드 타임아웃 시간 (초, 기본: 3600)"
    echo "  -q, --quiet           간단한 출력만 표시"
    echo "  -h, --help            이 도움말 표시"
    echo ""
    echo "예시:"
    echo "  $0 \"rez-build -i\"                        # 기본 모니터링"
    echo "  $0 -s 5 \"make -j4\"                       # 5단계 빌드 모니터링"
    echo "  $0 -l my-build.log \"ninja install\"       # 로그 파일 지정"
    echo "  $0 -t 7200 \"python setup.py install\"     # 2시간 타임아웃"
    echo ""
}

# 시간 포맷 함수
format_duration() {
    local duration=$1
    local hours=$((duration / 3600))
    local minutes=$(((duration % 3600) / 60))
    local seconds=$((duration % 60))
    
    if [ $hours -gt 0 ]; then
        printf "%dh %dm %ds" $hours $minutes $seconds
    elif [ $minutes -gt 0 ]; then
        printf "%dm %ds" $minutes $seconds
    else
        printf "%ds" $seconds
    fi
}

# 진행 상황 표시 함수
show_progress() {
    local message="$1"
    local timestamp=$(date '+%H:%M:%S')
    local elapsed=$(($(date +%s) - BUILD_START_TIME))
    local elapsed_str=$(format_duration $elapsed)
    
    if [ $TOTAL_STAGES -gt 0 ] && [ $CURRENT_STAGE -gt 0 ]; then
        local progress=$((CURRENT_STAGE * 100 / TOTAL_STAGES))
        echo -e "${BLUE}[$timestamp]${NC} ${CYAN}[${elapsed_str}]${NC} ${GREEN}[$CURRENT_STAGE/$TOTAL_STAGES - ${progress}%]${NC} $message"
    else
        echo -e "${BLUE}[$timestamp]${NC} ${CYAN}[${elapsed_str}]${NC} $message"
    fi
}

# 에러 처리 함수
handle_error() {
    local error_msg="$1"
    ERROR_COUNT=$((ERROR_COUNT + 1))
    show_progress "${RED}❌ ERROR #${ERROR_COUNT}:${NC} $error_msg"
    echo "$(date '+%Y-%m-%d %H:%M:%S') ERROR: $error_msg" >> "$LOG_FILE"
}

# 경고 처리 함수
handle_warning() {
    local warning_msg="$1"
    WARNING_COUNT=$((WARNING_COUNT + 1))
    show_progress "${YELLOW}⚠️  WARNING #${WARNING_COUNT}:${NC} $warning_msg"
    echo "$(date '+%Y-%m-%d %H:%M:%S') WARNING: $warning_msg" >> "$LOG_FILE"
}

# 빌드 단계 업데이트 함수
update_stage() {
    local stage_name="$1"
    CURRENT_STAGE=$((CURRENT_STAGE + 1))
    BUILD_STAGE="$stage_name"
    show_progress "${PURPLE}🔧 Stage ${CURRENT_STAGE}: $stage_name${NC}"
    echo "$(date '+%Y-%m-%d %H:%M:%S') STAGE: $stage_name" >> "$LOG_FILE"
}

# 실시간 로그 분석 함수
analyze_log_line() {
    local line="$1"
    
    # 에러 패턴 감지
    if echo "$line" | grep -qiE "(error|failed|fatal|abort|exception)"; then
        # 일반적인 로그가 아닌 실제 에러만 처리
        if ! echo "$line" | grep -qiE "(warning|note|info|\[INFO\]|\[DEBUG\])"; then
            handle_error "$line"
            return
        fi
    fi
    
    # 경고 패턴 감지
    if echo "$line" | grep -qiE "warning"; then
        handle_warning "$line"
        return
    fi
    
    # 빌드 단계 자동 감지 (일반적인 패턴들)
    if echo "$line" | grep -qiE "(configuring|configure|cmake|making|compiling|linking|installing|building)"; then
        local stage_keyword=$(echo "$line" | grep -oiE "(configuring|configure|cmake|making|compiling|linking|installing|building)" | head -1)
        if [ "$BUILD_STAGE" != "$stage_keyword" ]; then
            update_stage "$stage_keyword"
        fi
    fi
    
    # 진행률 감지 패턴
    if echo "$line" | grep -qE "\[[0-9]+/[0-9]+\]|\[[0-9]+%\]|Building.*\([0-9]+/[0-9]+\)"; then
        show_progress "📊 $line"
        return
    fi
    
    # 중요 메시지만 표시 (너무 많은 출력 방지)
    if echo "$line" | grep -qiE "(✅|❌|🔧|📦|⚠️|completed|success|finished|done|built|installed)"; then
        show_progress "$line"
    fi
}

# 빌드 실행 및 모니터링 함수
execute_build() {
    local build_command="$1"
    local timeout_duration="$2"
    
    show_progress "${GREEN}🚀 Starting build: $build_command${NC}"
    echo "$(date '+%Y-%m-%d %H:%M:%S') BUILD START: $build_command" >> "$LOG_FILE"
    
    # 빌드 실행 (실시간 출력 및 로그 저장)
    if [ -n "$timeout_duration" ]; then
        timeout "$timeout_duration" bash -c "$build_command" 2>&1 | while IFS= read -r line; do
            echo "$line" >> "$LOG_FILE"
            analyze_log_line "$line"
        done
        build_exit_code=${PIPESTATUS[0]}
    else
        bash -c "$build_command" 2>&1 | while IFS= read -r line; do
            echo "$line" >> "$LOG_FILE"
            analyze_log_line "$line"
        done
        build_exit_code=${PIPESTATUS[0]}
    fi
    
    return $build_exit_code
}

# 빌드 결과 요약 함수
show_build_summary() {
    local exit_code=$1
    local duration=$(($(date +%s) - BUILD_START_TIME))
    local duration_str=$(format_duration $duration)
    
    echo ""
    echo "═══════════════════════════════════════════════════════════════"
    echo -e "${WHITE}📊 Build Summary${NC}"
    echo "═══════════════════════════════════════════════════════════════"
    echo -e "Duration: ${CYAN}$duration_str${NC}"
    echo -e "Errors: ${RED}$ERROR_COUNT${NC}"
    echo -e "Warnings: ${YELLOW}$WARNING_COUNT${NC}"
    echo -e "Log file: ${BLUE}$LOG_FILE${NC}"
    
    if [ $exit_code -eq 0 ]; then
        echo -e "Status: ${GREEN}✅ BUILD SUCCESS${NC}"
    else
        echo -e "Status: ${RED}❌ BUILD FAILED (exit code: $exit_code)${NC}"
    fi
    echo "═══════════════════════════════════════════════════════════════"
    
    # 로그 파일에도 요약 저장
    {
        echo "$(date '+%Y-%m-%d %H:%M:%S') BUILD SUMMARY"
        echo "Duration: $duration_str"
        echo "Errors: $ERROR_COUNT"
        echo "Warnings: $WARNING_COUNT"
        echo "Exit Code: $exit_code"
    } >> "$LOG_FILE"
}

# 메인 함수
main() {
    local build_command=""
    local timeout_duration=""
    local quiet_mode=false
    
    # 기본 로그 파일명 설정
    LOG_FILE="auto-build-$(date +%Y%m%d-%H%M%S).log"
    
    # 인자 파싱
    while [[ $# -gt 0 ]]; do
        case $1 in
            -l|--log-file)
                LOG_FILE="$2"
                shift 2
                ;;
            -s|--stages)
                TOTAL_STAGES="$2"
                shift 2
                ;;
            -t|--timeout)
                timeout_duration="$2"
                shift 2
                ;;
            -q|--quiet)
                quiet_mode=true
                shift
                ;;
            -h|--help)
                show_help
                exit 0
                ;;
            -*)
                echo "Unknown option: $1"
                show_help
                exit 1
                ;;
            *)
                build_command="$1"
                break
                ;;
        esac
    done
    
    # 빌드 명령어 확인
    if [ -z "$build_command" ]; then
        echo "❌ Error: Build command is required"
        show_help
        exit 1
    fi
    
    # 빌드 시작 시간 기록
    BUILD_START_TIME=$(date +%s)
    
    # 로그 파일 초기화
    echo "Auto Build Monitoring System v1.0.0" > "$LOG_FILE"
    echo "Build started at: $(date)" >> "$LOG_FILE"
    echo "Command: $build_command" >> "$LOG_FILE"
    echo "----------------------------------------" >> "$LOG_FILE"
    
    # 신호 처리 (Ctrl+C 등)
    trap 'echo -e "\n${RED}❌ Build interrupted by user${NC}"; show_build_summary 130; exit 130' INT TERM
    
    # 빌드 실행
    execute_build "$build_command" "$timeout_duration"
    local exit_code=$?
    
    # 결과 요약 출력
    show_build_summary $exit_code
    
    exit $exit_code
}

# 스크립트 실행
main "$@"