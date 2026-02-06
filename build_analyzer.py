#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Auto Build System - Advanced Build Analyzer v1.0.0
빌드 로그를 분석하고 상세한 리포트를 생성하는 도구
"""

import os
import re
import sys
import json
import argparse
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from pathlib import Path

class BuildAnalyzer:
    def __init__(self, log_file):
        self.log_file = Path(log_file)
        self.errors = []
        self.warnings = []
        self.stages = []
        self.performance_data = []
        self.build_stats = {
            'total_duration': 0,
            'error_count': 0,
            'warning_count': 0,
            'stage_count': 0,
            'success': False
        }
        
    def parse_log(self):
        """로그 파일을 파싱하여 데이터 추출"""
        if not self.log_file.exists():
            raise FileNotFoundError(f"Log file not found: {self.log_file}")
        
        build_start_time = None
        build_end_time = None
        current_stage = None
        stage_start_time = None
        
        with open(self.log_file, 'r', encoding='utf-8', errors='ignore') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                # 시간 정보 추출
                timestamp_match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
                timestamp = None
                if timestamp_match:
                    timestamp = datetime.strptime(timestamp_match.group(1), '%Y-%m-%d %H:%M:%S')
                    if build_start_time is None:
                        build_start_time = timestamp
                    build_end_time = timestamp
                
                # 에러 감지
                if re.search(r'ERROR:', line, re.IGNORECASE):
                    error_msg = re.sub(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} ERROR:\s*', '', line)
                    self.errors.append({
                        'line': line_num,
                        'message': error_msg.strip(),
                        'timestamp': timestamp
                    })
                
                # 경고 감지
                elif re.search(r'WARNING:', line, re.IGNORECASE):
                    warning_msg = re.sub(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} WARNING:\s*', '', line)
                    self.warnings.append({
                        'line': line_num,
                        'message': warning_msg.strip(),
                        'timestamp': timestamp
                    })
                
                # 빌드 단계 감지
                elif re.search(r'STAGE:', line):
                    # 이전 단계 완료 처리
                    if current_stage and stage_start_time and timestamp:
                        stage_duration = (timestamp - stage_start_time).total_seconds()
                        self.stages[-1]['duration'] = stage_duration
                    
                    stage_name = re.sub(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} STAGE:\s*', '', line)
                    current_stage = stage_name.strip()
                    stage_start_time = timestamp
                    
                    self.stages.append({
                        'name': current_stage,
                        'start_time': timestamp,
                        'duration': 0,
                        'line': line_num
                    })
                
                # 성공/실패 감지
                elif re.search(r'BUILD SUCCESS|✅.*SUCCESS', line, re.IGNORECASE):
                    self.build_stats['success'] = True
                elif re.search(r'BUILD FAILED|❌.*FAILED', line, re.IGNORECASE):
                    self.build_stats['success'] = False
        
        # 마지막 단계 처리
        if current_stage and stage_start_time and build_end_time:
            stage_duration = (build_end_time - stage_start_time).total_seconds()
            if self.stages:
                self.stages[-1]['duration'] = stage_duration
        
        # 통계 계산
        if build_start_time and build_end_time:
            self.build_stats['total_duration'] = (build_end_time - build_start_time).total_seconds()
        
        self.build_stats['error_count'] = len(self.errors)
        self.build_stats['warning_count'] = len(self.warnings)
        self.build_stats['stage_count'] = len(self.stages)
    
    def analyze_error_patterns(self):
        """에러 패턴 분석"""
        error_patterns = Counter()
        
        for error in self.errors:
            msg = error['message'].lower()
            
            # 일반적인 에러 패턴들
            if 'no such file' in msg or 'not found' in msg:
                error_patterns['File Not Found'] += 1
            elif 'permission denied' in msg:
                error_patterns['Permission Denied'] += 1
            elif 'compiler error' in msg or 'compilation failed' in msg:
                error_patterns['Compilation Error'] += 1
            elif 'linking failed' in msg or 'undefined reference' in msg:
                error_patterns['Linking Error'] += 1
            elif 'cmake' in msg:
                error_patterns['CMake Error'] += 1
            elif 'python' in msg:
                error_patterns['Python Error'] += 1
            elif 'library' in msg or '.so' in msg:
                error_patterns['Library Error'] += 1
            else:
                error_patterns['Other'] += 1
        
        return dict(error_patterns)
    
    def analyze_performance(self):
        """성능 분석"""
        if not self.stages:
            return {}
        
        stage_durations = [(stage['name'], stage['duration']) for stage in self.stages if stage['duration'] > 0]
        stage_durations.sort(key=lambda x: x[1], reverse=True)
        
        total_stage_time = sum(duration for _, duration in stage_durations)
        
        performance_analysis = {
            'slowest_stages': stage_durations[:5],  # 상위 5개 느린 단계
            'total_stage_time': total_stage_time,
            'average_stage_time': total_stage_time / len(stage_durations) if stage_durations else 0
        }
        
        return performance_analysis
    
    def generate_report(self, output_format='text'):
        """분석 리포트 생성"""
        self.parse_log()
        
        error_patterns = self.analyze_error_patterns()
        performance = self.analyze_performance()
        
        if output_format == 'json':
            return self._generate_json_report(error_patterns, performance)
        else:
            return self._generate_text_report(error_patterns, performance)
    
    def _generate_text_report(self, error_patterns, performance):
        """텍스트 형식 리포트 생성"""
        def format_duration(seconds):
            if seconds >= 3600:
                return f"{seconds/3600:.1f}h"
            elif seconds >= 60:
                return f"{seconds/60:.1f}m"
            else:
                return f"{seconds:.1f}s"
        
        report = []
        report.append("🛠️  Auto Build System - Build Analysis Report")
        report.append("=" * 60)
        report.append("")
        
        # 기본 통계
        report.append("📊 Build Statistics:")
        report.append(f"   Total Duration: {format_duration(self.build_stats['total_duration'])}")
        report.append(f"   Build Status: {'✅ SUCCESS' if self.build_stats['success'] else '❌ FAILED'}")
        report.append(f"   Errors: {self.build_stats['error_count']}")
        report.append(f"   Warnings: {self.build_stats['warning_count']}")
        report.append(f"   Build Stages: {self.build_stats['stage_count']}")
        report.append("")
        
        # 빌드 단계별 분석
        if self.stages:
            report.append("🔧 Build Stages Analysis:")
            for i, stage in enumerate(self.stages, 1):
                duration = format_duration(stage['duration'])
                report.append(f"   {i}. {stage['name']} - {duration}")
            report.append("")
        
        # 성능 분석
        if performance.get('slowest_stages'):
            report.append("⏱️  Performance Analysis:")
            report.append("   Slowest Stages:")
            for stage_name, duration in performance['slowest_stages']:
                percentage = (duration / performance['total_stage_time']) * 100 if performance['total_stage_time'] > 0 else 0
                report.append(f"   • {stage_name}: {format_duration(duration)} ({percentage:.1f}%)")
            report.append("")
        
        # 에러 패턴 분석
        if error_patterns:
            report.append("❌ Error Pattern Analysis:")
            for pattern, count in sorted(error_patterns.items(), key=lambda x: x[1], reverse=True):
                report.append(f"   • {pattern}: {count} occurrences")
            report.append("")
        
        # 최근 에러들
        if self.errors:
            report.append("🔍 Recent Errors:")
            for error in self.errors[-5:]:  # 마지막 5개 에러
                report.append(f"   Line {error['line']}: {error['message'][:80]}...")
            report.append("")
        
        # 권장사항
        report.append("💡 Recommendations:")
        if self.build_stats['error_count'] > 0:
            report.append("   • Review error messages and fix compilation issues")
        if self.build_stats['warning_count'] > 10:
            report.append("   • Consider fixing warnings to improve code quality")
        if performance.get('slowest_stages'):
            slowest_stage = performance['slowest_stages'][0]
            report.append(f"   • Focus optimization on '{slowest_stage[0]}' stage")
        if not self.build_stats['success']:
            report.append("   • Check the last few errors for root cause analysis")
        
        return "\n".join(report)
    
    def _generate_json_report(self, error_patterns, performance):
        """JSON 형식 리포트 생성"""
        return json.dumps({
            'build_stats': self.build_stats,
            'stages': self.stages,
            'errors': self.errors,
            'warnings': self.warnings,
            'error_patterns': error_patterns,
            'performance': performance,
            'generated_at': datetime.now().isoformat()
        }, indent=2, default=str)

def main():
    parser = argparse.ArgumentParser(description='Auto Build System - Build Analyzer v1.0.0')
    parser.add_argument('log_file', help='빌드 로그 파일 경로')
    parser.add_argument('-f', '--format', choices=['text', 'json'], default='text',
                       help='출력 형식 (기본: text)')
    parser.add_argument('-o', '--output', help='출력 파일 경로 (기본: stdout)')
    
    args = parser.parse_args()
    
    try:
        analyzer = BuildAnalyzer(args.log_file)
        report = analyzer.generate_report(args.format)
        
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(report)
            print(f"✅ Analysis report saved to: {args.output}")
        else:
            print(report)
    
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()