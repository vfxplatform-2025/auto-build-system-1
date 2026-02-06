# -*- coding: utf-8 -*-

name = "auto-build-system"
version = "1.0.0"

authors = ["M83", "Claude AI Assistant"]

description = "Intelligent Auto Build Monitoring and Analysis System with Claude AI Integration"

requires = [
    "python-3.13.2",
]

build_requires = [
    "python-3.13.2",
]

tools = [
    "monitor_build.sh",
    "build_analyzer.py", 
    "claude_build_assistant.py",
]

def commands():
    import os
    env.PATH.prepend("{root}/bin")
    env.PYTHONPATH.prepend("{root}/lib/python")
    
    # 스크립트 별칭 설정
    env.MONITOR_BUILD = "{root}/bin/monitor_build.sh"
    env.BUILD_ANALYZER = "{root}/bin/build_analyzer.py"
    env.CLAUDE_ASSISTANT = "{root}/bin/claude_build_assistant.py"

uuid = "auto-build-system-1.0.0"