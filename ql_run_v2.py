#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
青龙面板专用运行脚本 V2.0
支持定时抓取和定时推送功能

青龙面板定时任务配置建议：
1. 抓取任务：0 */30 8-20 * * 1-5  (工作日8:00-20:00每半小时执行一次)
2. 推送任务：0 0 9,10,12,16,20 * * 1-5  (工作日9点、10点、12点、16点、20点各执行一次)

或者使用自动模式：
- 自动任务：0 */30 8-20 * * 1-5 和 0 0 9,10,12,16,20 * * 1-5
"""

import sys
import os

# 添加当前目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

def main():
    """青龙面板主入口"""
    try:
        # 导入V2.0版本的主模块
        from main_v2 import main as main_v2
        
        # 设置自动模式运行
        sys.argv = ['ql_run_v2.py', '--mode', 'auto']
        
        # 执行主程序
        main_v2()
        
    except ImportError as e:
        print(f"导入模块失败: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"执行失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()