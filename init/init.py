# =============================================================================
# init/init.py - 初始化模块
# 职责：在程序启动时进行一系列前置检查，确保环境满足运行条件
#   1. 检查是否具有管理员/root 权限
#   2. 检查 iOS 设备是否通过 USB 连接
#   3. 检查 iOS 版本是否 ≥ 17
#   4. 检查并提示开启开发者模式
# =============================================================================

# 导入 sys 模块，用于退出程序 (sys.exit) 和判断操作系统 (sys.platform)
import sys
# 导入 ctypes 模块，用于调用 Windows 系统 API 检查管理员权限
import ctypes
# 导入 os 模块，用于 macOS 上检查用户 ID（root 权限）
import os

# 从自定义 driver/connect.py 模块导入设备连接相关的函数
from driver import connect

# =============================================================================
# init() - 执行所有初始化检查
# =============================================================================
def init():
    # ---- 第一步：检查管理员/root 权限 ----
    # 因为创建虚拟网卡（tun 设备）需要系统级权限

    if sys.platform == "win32":
        # sys.platform == "win32" 表示当前运行在 Windows 系统上
        # ctypes.windll.shell32.IsUserAnAdmin() 返回 True 表示当前用户是管理员
        if not ctypes.windll.shell32.IsUserAnAdmin():
            # 不是管理员，打印提示并退出（exit code 1 表示异常退出）
            print("请以管理员权限运行")
            sys.exit(1)

    elif sys.platform == "darwin":
        # sys.platform == "darwin" 表示当前运行在 macOS 系统上
        # os.geteuid() 获取当前用户的有效用户 ID，root 用户的 UID 为 0
        if os.geteuid() != 0:
            print("请以root权限运行")
            sys.exit(1)

    else:
        # 既不是 Windows 也不是 macOS，不支持该平台
        print("仅支持macOS和Windows")
        sys.exit(1)

    # ---- 第二步：获取设备的锁定客户端 ----
    # get_usbmux_lockdownclient() 通过 USB 连接设备，返回一个 LockdownClient 对象
    # 如果设备未连接，会循环等待用户连接设备后按回车重试
    lockdown = connect.get_usbmux_lockdownclient()

    # ---- 第三步：检查 iOS 版本 ----
    # get_version() 从 lockdown 信息中提取 ProductVersion（iOS 系统版本号）
    version = connect.get_version(lockdown)
    print(f"Your system version is {version}")

    # iOS 版本必须 ≥ 17，因为 iOS 17 才开始支持远程服务发现（RSD）隧道
    # split(".") 按点号分割版本号，取第一部分（主版本号）
    if version.split(".")[0] < "17":
        print(f"仅支持17及以上版本")
        sys.exit(1)

    # ---- 第四步：检查开发者模式 ----
    # get_developer_mode_status() 查询设备是否已开启开发者模式
    developer_mode_status = connect.get_developer_mode_status(lockdown)
    if not developer_mode_status:
        # 开发者模式未开启，尝试通过 AMFI 服务让"开发者模式"开关在设备设置中显现
        # 但用户仍需手动去设置中开启
        connect.reveal_developer_mode(lockdown)
        print("您未开启开发者模式，请打开设备的 设置-隐私与安全性-开发者模式 来开启，开启后需要重启并输入密码，完成后再次运行此程序")
        sys.exit(1)
