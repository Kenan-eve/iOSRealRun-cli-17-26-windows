# =============================================================================
# driver/connect.py - iOS 设备连接与隧道模块
# 职责：
#   1. 通过 USB 获取设备的 LockdownClient（设备锁定服务客户端）
#   2. 检查设备信息：iOS 版本、开发者模式状态
#   3. 启用开发者模式
#   4. 建立与设备的远程 TCP 隧道
# =============================================================================

# 导入 logging 模块，记录日志
import logging
# 导入 multiprocessing 模块，用于进程间通信队列
import multiprocessing

# 从 pymobiledevice3 导入 USB 多路连接（usbmux）的创建函数和 LockdownClient 类型
# usbmux 是 Apple 的 USB 多路复用协议，通过 USB 与设备上的各种服务通信
from pymobiledevice3.lockdown import create_using_usbmux, LockdownClient

# 导入远程隧道相关的工具函数
from pymobiledevice3.cli.remote import install_driver_if_required  # Windows 下安装虚拟网卡驱动
from pymobiledevice3.cli.remote import select_device, RemoteServiceDiscoveryService  # 选择设备、RSD 服务
from pymobiledevice3.cli.remote import start_tunnel     # 启动隧道的异步上下文管理器
from pymobiledevice3.cli.remote import verify_tunnel_imports  # 验证隧道所需的库是否都已安装
from pymobiledevice3.remote.common import TunnelProtocol      # 隧道协议枚举（QUIC / TCP）

# 导入 AMFI 服务（Apple Mobile File Integrity）
# AMFI 用于与 iOS 安全机制交互，如开启开发者模式、挂载开发者磁盘镜像
from pymobiledevice3.services.amfi import AmfiService

# 导入自定义异常：没有设备连接时抛出
from pymobiledevice3.exceptions import NoDeviceConnectedError

# =============================================================================
# get_usbmux_lockdownclient() - 获取设备的 LockdownClient
# 返回值：LockdownClient 对象，用于与设备的基础服务通信
#
# Lockdown 是 iOS 设备的"锁服务"，相当于设备的门卫：
#   必须先通过 lockdown 建立连接，才能访问设备上的其他服务（文件系统、调试等）
# =============================================================================
def get_usbmux_lockdownclient():
    while True:
        try:
            # 尝试通过 USB 创建 lockdown 客户端连接
            lockdown = create_using_usbmux()
        except NoDeviceConnectedError:
            # 没有检测到连接的 iOS 设备，提示用户连接后按回车重试
            print("请连接设备后按回车...")
            input()  # 等待用户按回车
        else:
            # 连接成功，跳出循环
            break

    # 设备已连接，但还需要确保设备已解锁（没有锁屏密码保护）
    while True:
        lockdown = create_using_usbmux()
        # all_values 是设备的所有基础信息字典
        # PasswordProtected 为 True 表示设备已锁定（输入了密码但未解锁桌面）
        if lockdown.all_values.get("PasswordProtected"):
            print("请解锁设备后按回车...")
            input()
        else:
            break

    # 设备已连接且已解锁，返回最终的 lockdown 客户端
    return create_using_usbmux()


# =============================================================================
# get_version() - 获取设备的 iOS 系统版本
# 参数：lockdown - LockdownClient 对象
# 返回值：版本号字符串，如 "18.7.7"
# =============================================================================
def get_version(lockdown: LockdownClient):
    # ProductVersion 是设备信息中的一个字段，存储 iOS 版本号
    return lockdown.all_values.get("ProductVersion")


# =============================================================================
# get_developer_mode_status() - 查询设备是否开启了开发者模式
# 返回值：True 表示已开启，False 表示未开启
# =============================================================================
def get_developer_mode_status(lockdown: LockdownClient):
    # developer_mode_status 是 lockdown 对象的属性，直接返回开发者模式状态
    return lockdown.developer_mode_status


# =============================================================================
# reveal_developer_mode() - 让"开发者模式"开关在设备设置中显示出来
# iOS 17+ 中，开发者模式默认是隐藏的，需要通过 AMFI 服务创建标记文件才能看到开关
# 注意：此函数只是让开关出现，用户仍需手动去设置中开启
# =============================================================================
def reveal_developer_mode(lockdown: LockdownClient):
    # AMFI（Apple Mobile File Integrity）是 iOS 的安全机制
    # create_amfi_show_override_path_file() 创建一个标记文件
    # 让"设置 → 隐私与安全性 → 开发者模式"菜单项显示出来
    AmfiService(lockdown).create_amfi_show_override_path_file()


# =============================================================================
# enable_developer_mode() - 通过代码直接开启开发者模式
# 注意：通常还需要用户在设备上确认
# =============================================================================
def enable_developer_mode(lockdown: LockdownClient):
    AmfiService(lockdown).enable_developer_mode()


# =============================================================================
# get_serverrsd() - 获取远程服务发现（RSD）对象
# 返回值：RemoteServiceDiscoveryService 对象
#
# RSD 是 iOS 17+ 的新特性，用于发现设备上可用的远程服务
# 建立隧道前必须先获取 RSD 对象
# =============================================================================
def get_serverrsd():
    # Windows 下安装 WeTest 虚拟网卡驱动（用于数据隧道）
    install_driver_if_required()

    # 验证隧道所需的第三方库都已正确安装
    if not verify_tunnel_imports():
        exit(1)

    # select_device(None) 扫描并选择连接的 iOS 设备
    # 参数 None 表示自动选择第一台（也是唯一一台）设备
    # 返回一个 RemoteServiceDiscoveryService 对象
    return select_device(None)


# =============================================================================
# tunnel() - 异步函数，建立并维持与设备的 TCP 隧道
# 参数：
#   rsd   - RemoteServiceDiscoveryService 对象
#   queue - multiprocessing.Queue，用于将隧道地址传回主进程
#
# 这是一个 async def 协程函数，运行在子进程的 asyncio 事件循环中
# =============================================================================
async def tunnel(rsd: RemoteServiceDiscoveryService, queue: multiprocessing.Queue):
    # start_tunnel() 是 pymobiledevice3 提供的异步上下文管理器
    # 参数说明：
    #   rsd      - 远程服务发现对象
    #   None     - secrets 日志文件路径，None 表示不记录
    #   protocol - 使用 TCP 协议（iOS 18.2+ 已移除对 QUIC 协议的支持）
    #
    # async with 进入时自动建立隧道，退出时自动关闭隧道
    async with start_tunnel(rsd, None, protocol=TunnelProtocol.TCP) as tunnel_result:
        # tunnel_result.address - 隧道本地地址（通常是 127.0.0.1）
        # tunnel_result.port    - 隧道本地端口
        # 通过队列将地址和端口发送给主进程
        queue.put((tunnel_result.address, tunnel_result.port))

        # 等待隧道关闭（阻塞当前协程，直到隧道被远端关闭或出现错误）
        # 这个调用让隧道保持打开状态，主进程通过这个隧道与设备通信
        await tunnel_result.client.wait_closed()
