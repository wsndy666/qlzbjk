#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青龙面板专用运行脚本
用于青龙面板定时任务调度
"""

import os
import sys

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# 导入主程序
from main import main

if __name__ == "__main__":
    # 设置工作目录
    os.chdir(current_dir)
    
    # 运行主程序
    main()
