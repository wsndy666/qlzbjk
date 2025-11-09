# -*- coding: utf-8 -*-
"""
青龙环境下安装Playwright浏览器驱动和系统依赖的脚本
"""

import subprocess
import sys
import time

def run_command(command, timeout=300):
    """运行命令并返回结果"""
    try:
        print(f"\n正在执行: {' '.join(command)}")
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result
    except Exception as e:
        print(f"执行命令时出错: {str(e)}")
        return None

def print_result(result):
    """打印命令执行结果"""
    if result:
        print("标准输出:")
        print(result.stdout)
        print("标准错误:")
        print(result.stderr)
        return result.returncode == 0
    return False

print("开始在青龙环境中安装Playwright浏览器驱动和系统依赖...")
print("这可能需要一些时间，请耐心等待...")

try:
    # 步骤0: 先安装playwright模块
    print("\n=== 步骤0: 安装Playwright Python模块 ===")
    pip_result = run_command([sys.executable, "-m", "pip", "install", "playwright>=1.40.0"], timeout=300)
    pip_success = print_result(pip_result)
    
    if not pip_success:
        print("\n⚠️  Playwright模块安装失败，尝试使用--user选项...")
        pip_user_result = run_command([sys.executable, "-m", "pip", "install", "--user", "playwright>=1.40.0"], timeout=300)
        pip_success = print_result(pip_user_result)
    
    if not pip_success:
        print("\n❌ Playwright模块安装失败，请检查网络连接或青龙面板的依赖管理设置")
        # 即使pip安装失败，我们仍然尝试继续执行，看看是否能找到playwright
    
    # 步骤1: 安装浏览器驱动
    print("\n=== 步骤1: 安装Playwright浏览器驱动 ===")
    install_result = run_command([sys.executable, "-m", "playwright", "install"], timeout=300)
    install_success = print_result(install_result)
    
    # 步骤2: 安装系统依赖
    print("\n=== 步骤2: 安装系统依赖 ===")
    # 注意: 在青龙环境中，install-deps可能需要root权限
    # 这里我们尝试执行，如果失败会在输出中提供替代方案
    deps_result = run_command([sys.executable, "-m", "playwright", "install-deps"], timeout=300)
    deps_success = print_result(deps_result)
    
    # 步骤3: 尝试使用--with-deps选项（集成方案）
    if not (install_success and deps_success):
        print("\n=== 步骤3: 尝试使用集成安装方案 ===")
        with_deps_result = run_command([sys.executable, "-m", "playwright", "install", "--with-deps"], timeout=300)
        with_deps_success = print_result(with_deps_result)
    else:
        with_deps_success = True
    
    # 总结安装结果
    print("\n=== 安装总结 ===")
    if with_deps_success or (install_success and deps_success):
        print("✅ Playwright安装过程完成!")
    else:
        print("❌ Playwright安装过程遇到问题")
    
    print("\n📝 后续步骤:")
    print("1. 在青龙面板中重新运行您的爬虫脚本")
    print("2. 重要: 在青龙面板中正确安装依赖的方法:")
    print("   - 进入青龙面板 → 依赖管理 → Python3 → 添加依赖")
    print("   - 添加 'playwright>=1.40.0' 到依赖列表")
    print("   - 等待安装完成后，再运行此安装脚本")
    print("3. 如果仍然出现系统依赖错误，可以尝试以下方法:")
    print("   - 在青龙容器中手动运行: apt-get update && apt-get install -y libglib2.0-0 libnspr4 libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libatspi2.0-0 libx11-6 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxrandr2 libgbm1 libxcb1 libxkbcommon0 libasound2")
    print("   - 或者使用特权模式运行青龙容器")
    print("4. 也可以考虑使用不需要浏览器的抓取方式，如直接使用requests库")
    print("5. 检查青龙容器的网络连接和存储空间是否充足")
        
except subprocess.TimeoutExpired:
    print("\n❌ 安装超时，请检查网络连接或重试")
except Exception as e:
    print(f"\n❌ 安装过程中发生错误: {str(e)}")
    print("\n💡 建议:")
    print("1. 确认青龙容器有足够的网络权限和存储空间")
    print("2. 考虑在青龙面板中手动执行: playwright install && playwright install-deps")
    print("3. 或者尝试使用 --no-deps 参数安装浏览器: playwright install --no-deps")
    
finally:
    print("\n安装脚本执行完成")
