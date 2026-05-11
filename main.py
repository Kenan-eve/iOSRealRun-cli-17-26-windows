# =============================================================================
# main.py - 程序入口文件
# 职责：初始化设备 → 建立隧道 → 读取路线 → 循环发送定位 → 安全退出
# =============================================================================

# 导入 signal 模块，用于捕获 Ctrl+C 信号（即用户按 Ctrl+C 终止程序）
import signal
# 导入 logging 模块，用于记录程序运行日志（info、debug、error 等级别）
import logging
# 导入 coloredlogs 模块，让控制台输出的日志带有颜色，方便区分不同级别
import coloredlogs
# 导入 os 模块，用于读取环境变量（如 DEBUG 开关）
import os

# 导入自定义的 driver/location.py 模块，提供设置/清除模拟定位的函数
from driver import location

# 导入 pymobiledevice3 库中的远程服务发现类，用于与 iOS 设备建立连接
from pymobiledevice3.cli.remote import RemoteServiceDiscoveryService
# 导入 pymobiledevice3 库中的 DVT 安全代理服务类，用于发送定位数据
from pymobiledevice3.cli.developer import DvtSecureSocketProxyService

# 导入自定义模块
from init import init      # 初始化模块：检查权限、iOS 版本、开发者模式
from init import tunnel    # 隧道模块：在子进程中建立与设备的通信隧道
from init import route     # 路线模块：从文件中读取路线坐标

import run     # 运行模块：核心算法（坐标转换、插值、发送定位）
import config  # 配置模块：读取 config.yaml 配置文件

# =============================================================================
# 日志配置
# =============================================================================

# 从环境变量中读取 DEBUG 开关（设置了 DEBUG=1 则开启调试日志）
debug = os.environ.get("DEBUG", False)

# 设置默认日志级别为 INFO（只显示重要信息）
coloredlogs.install(level=logging.INFO)

# 设置第三方库的日志级别：
# - 如果是调试模式，显示第三方库的 DEBUG 日志
# - 否则只显示 WARNING 以上，避免第三方库刷屏
logging.getLogger('wintun').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('quic').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('asyncio').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('zeroconf').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('parso.cache').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('parso.cache.pickle').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('parso.python.diff').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('humanfriendly.prompts').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('blib2to3.pgen2.driver').setLevel(logging.DEBUG if debug else logging.WARNING)
logging.getLogger('urllib3.connectionpool').setLevel(logging.DEBUG if debug else logging.WARNING)


# =============================================================================
# main() - 主函数，程序的真正入口
# =============================================================================
def main():
    # 创建属于当前模块的日志记录器，方便在日志中区分消息来源
    logger = logging.getLogger(__name__)
    # 再次设置日志级别（确保当前模块的日志也生效）
    coloredlogs.install(level=logging.INFO)
    logger.setLevel(logging.INFO)
    # 如果开启了调试模式，把日志级别提升到 DEBUG
    if debug:
        logger.setLevel(logging.DEBUG)
        coloredlogs.install(level=logging.DEBUG)

    # ---- 第一步：初始化 ----
    # init.init() 会依次进行：
    #   1. 检查是否以管理员/root 权限运行
    #   2. 通过 USB 检查设备是否连接
    #   3. 检查 iOS 版本是否 ≥ 17
    #   4. 检查开发者模式是否已开启
    init.init()
    logger.info("init done")  # 初始化完成

    # ---- 第二步：启动通信隧道 ----
    logger.info("starting tunnel")

    # 临时忽略 SIGINT 信号（Ctrl+C），防止在隧道建立期间被中断导致状态不一致
    # save 保存原始的信号处理器，后续需要恢复
    original_sigint_handler = signal.signal(signal.SIGINT, signal.SIG_IGN)

    # tunnel.tunnel() 在子进程中启动 asyncio 事件循环，建立与设备的 TCP 隧道
    # 返回三个值：
    #   process - 子进程对象，用于后续终止
    #   address - 隧道的 IP 地址（通常是 127.0.0.1）
    #   port    - 隧道的端口号
    process, address, port = tunnel.tunnel()

    # 恢复原始的 SIGINT 处理器，现在可以正常响应 Ctrl+C 了
    signal.signal(signal.SIGINT, original_sigint_handler)
    logger.info("tunnel started")

    try:
        # 调试模式下输出隧道的地址和端口
        logger.debug(f"tunnel address: {address}, port: {port}")

        # ---- 第三步：读取路线 ----
        # route.get_route() 从配置指定的文件中读取坐标列表
        loc = route.get_route()
        logger.info(f"got route from {config.config.routeConfig}")

        # ---- 第四步：建立定位服务连接 ----
        # RemoteServiceDiscoveryService：远程服务发现，通过隧道地址连接设备
        with RemoteServiceDiscoveryService((address, port)) as rsd:
            # DvtSecureSocketProxyService：DVT 安全代理，用于发送定位等开发数据
            with DvtSecureSocketProxyService(rsd) as dvt:
                try:
                    # 打印提示信息：当前模拟的速度和操作说明
                    print(f"已开始模拟跑步，速度大约为 {config.config.v} m/s")
                    print("会无限循环，按 Ctrl+C 退出")
                    print("请勿直接关闭窗口，否则无法还原正常定位")

                    # ---- 第五步：循环发送定位 ----
                    # run.run() 会无限循环执行路线，每圈结束打印"跑完一圈了"
                    # 参数：dvt=设备连接, loc=路线坐标列表, v=速度(m/s)
                    run.run(dvt, loc, config.config.v)


                except KeyboardInterrupt:
                    # 用户按了 Ctrl+C，触发内层中断
                    logger.debug("get KeyboardInterrupt (inner)")
                    logger.debug(f"Is process alive? {process.is_alive()}")
                finally:
                    # 无论是否异常，finally 块中的代码都会执行
                    # 这是最关键的步骤：清除设备的模拟定位，恢复真实位置
                    logger.debug(f"Is process alive? {process.is_alive()}")
                    logger.debug("Start to clear location")
                    location.clear_location(dvt)  # 调用 pymobiledevice3 清除模拟定位
                    logger.info("Location cleared")

    except KeyboardInterrupt:
        # 外层 Ctrl+C 捕获（在建立连接之前或之后触发）
        logger.debug("get KeyboardInterrupt (outer)")
    finally:
        # ---- 第六步：清理 ----
        # 终止隧道子进程，释放资源
        logger.debug(f"Is process alive? {process.is_alive()}")
        logger.debug("terminating tunnel process")
        process.terminate()  # 向子进程发送终止信号
        logger.info("tunnel process terminated")
        print("Bye")


# =============================================================================
# 程序入口：当直接运行 main.py 时，调用 main() 函数
# __name__ 是 Python 内置变量，直接运行时为 "__main__"，被导入时为模块名
# =============================================================================
if __name__ == "__main__":
    import multiprocessing
    import traceback
    multiprocessing.freeze_support()
    try:
        main()
    except Exception as e:
        print("\n" + "=" * 60)
        print("程序运行出错，请将以下信息复制给开发者：")
        print("=" * 60)
        traceback.print_exc()
        print("=" * 60)
        input("按回车键退出...")
        raise
