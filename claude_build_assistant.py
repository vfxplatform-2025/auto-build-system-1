#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto Build System - Claude Build Assistant v1.0.0
Claude와 함께 빌드 문제를 해결하는 상호작용 도구
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime

class ClaudeBuildAssistant:
    def __init__(self):
        self.build_context = {}
        self.error_history = []
        self.success_patterns = []
        
    def analyze_build_failure(self, log_file):
        """빌드 실패 분석 및 Claude용 컨텍스트 생성"""
        if not Path(log_file).exists():
            return {"error": f"Log file not found: {log_file}"}
        
        # 빌드 분석기 실행
        analyzer_script = Path(__file__).parent / "build_analyzer.py"
        try:
            result = subprocess.run([
                sys.executable, str(analyzer_script), 
                log_file, "-f", "json"
            ], capture_output=True, text=True, check=True)
            
            analysis = json.loads(result.stdout)
        except Exception as e:
            return {"error": f"Failed to analyze log: {e}"}
        
        # Claude용 요약 생성
        context = self._generate_claude_context(analysis, log_file)
        return context
    
    def _generate_claude_context(self, analysis, log_file):
        """Claude에게 제공할 컨텍스트 생성"""
        context = {
            "build_summary": {
                "log_file": str(log_file),
                "status": "SUCCESS" if analysis['build_stats']['success'] else "FAILED",
                "duration": f"{analysis['build_stats']['total_duration']:.1f}s",
                "errors": analysis['build_stats']['error_count'],
                "warnings": analysis['build_stats']['warning_count'],
                "stages": analysis['build_stats']['stage_count']
            },
            "key_issues": [],
            "error_patterns": analysis.get('error_patterns', {}),
            "recent_errors": [],
            "build_stages": [stage['name'] for stage in analysis.get('stages', [])],
            "recommendations": []
        }
        
        # 핵심 이슈 추출
        if analysis['build_stats']['error_count'] > 0:
            recent_errors = analysis.get('errors', [])[-5:]  # 최근 5개 에러
            for error in recent_errors:
                context["recent_errors"].append({
                    "line": error['line'],
                    "message": error['message'][:200],  # 처음 200자만
                    "timestamp": str(error.get('timestamp', ''))
                })
        
        # 에러 패턴 기반 권장사항
        if 'File Not Found' in analysis.get('error_patterns', {}):
            context["recommendations"].append("파일 경로 및 의존성 확인 필요")
        if 'Compilation Error' in analysis.get('error_patterns', {}):
            context["recommendations"].append("컴파일러 설정 및 헤더 파일 확인 필요")
        if 'Library Error' in analysis.get('error_patterns', {}):
            context["recommendations"].append("라이브러리 경로 및 링킹 설정 확인 필요")
        
        return context
    
    def generate_claude_prompt(self, context, additional_info=""):
        """Claude에게 보낼 프롬프트 생성"""
        prompt_parts = [
            "🛠️ Auto Build System에서 빌드 문제가 발생했습니다.",
            "",
            "## 📊 빌드 상황:",
            f"- 상태: {context['build_summary']['status']}",
            f"- 소요시간: {context['build_summary']['duration']}",
            f"- 에러 수: {context['build_summary']['errors']}",
            f"- 경고 수: {context['build_summary']['warnings']}",
            f"- 로그 파일: {context['build_summary']['log_file']}",
            ""
        ]
        
        if context['build_stages']:
            prompt_parts.extend([
                "## 🔧 빌드 단계:",
                "- " + "\n- ".join(context['build_stages']),
                ""
            ])
        
        if context['recent_errors']:
            prompt_parts.extend([
                "## ❌ 최근 에러들:",
                ""
            ])
            for i, error in enumerate(context['recent_errors'], 1):
                prompt_parts.append(f"{i}. Line {error['line']}: {error['message']}")
            prompt_parts.append("")
        
        if context['error_patterns']:
            prompt_parts.extend([
                "## 📈 에러 패턴 분석:",
                ""
            ])
            for pattern, count in context['error_patterns'].items():
                prompt_parts.append(f"- {pattern}: {count}회")
            prompt_parts.append("")
        
        if context['recommendations']:
            prompt_parts.extend([
                "## 💡 시스템 권장사항:",
                "- " + "\n- ".join(context['recommendations']),
                ""
            ])
        
        if additional_info:
            prompt_parts.extend([
                "## ℹ️ 추가 정보:",
                additional_info,
                ""
            ])
        
        prompt_parts.extend([
            "## 🤖 요청사항:",
            "위 정보를 바탕으로 빌드 문제를 분석하고 해결 방법을 제시해주세요.",
            "가능하다면 단계별 해결 과정을 함께 진행할 수 있도록 도와주세요."
        ])
        
        return "\n".join(prompt_parts)
    
    def save_context(self, context, output_file="build_context.json"):
        """분석 컨텍스트를 파일로 저장"""
        context['generated_at'] = datetime.now().isoformat()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(context, f, indent=2, ensure_ascii=False)
        
        return output_file

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Claude Build Assistant - 빌드 문제 분석 및 Claude 상호작용 도구')
    parser.add_argument('log_file', help='빌드 로그 파일 경로')
    parser.add_argument('-i', '--info', help='추가 정보 (빌드 환경, 시도한 방법 등)')
    parser.add_argument('-o', '--output', help='컨텍스트 저장 파일 (기본: build_context.json)')
    parser.add_argument('--context-only', action='store_true', help='컨텍스트만 저장하고 프롬프트는 출력하지 않음')
    
    args = parser.parse_args()
    
    assistant = ClaudeBuildAssistant()
    
    print("🔍 빌드 로그 분석 중...")
    context = assistant.analyze_build_failure(args.log_file)
    
    if "error" in context:
        print(f"❌ 분석 실패: {context['error']}")
        sys.exit(1)
    
    # 컨텍스트 저장
    output_file = args.output or "build_context.json"
    saved_file = assistant.save_context(context, output_file)
    print(f"💾 분석 결과 저장: {saved_file}")
    
    if not args.context_only:
        print("\n" + "="*60)
        print("📋 Claude에게 보낼 프롬프트:")
        print("="*60)
        
        prompt = assistant.generate_claude_prompt(context, args.info or "")
        print(prompt)
        
        print("\n" + "="*60)
        print("💡 사용법:")
        print("위 프롬프트를 복사해서 Claude에게 보내주세요.")
        print("또는 Claude Code에서 다음과 같이 말씀해주세요:")
        print(f'"Auto Build System에서 빌드 실패 분석을 도와줘. 컨텍스트는 {saved_file}에 있어."')

if __name__ == '__main__':
    main()