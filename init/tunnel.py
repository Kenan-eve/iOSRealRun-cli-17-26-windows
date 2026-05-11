# =============================================================================
# init/tunnel.py - 隧道启动模块
# 职责：在独立子进程中启动与 iOS 设备的 TCP 通信隧道
#       通过 multiprocessing.Queue 将隧道地址传回主进程
# =============================================================================

# 导入 asyncio 模块，用于在子进程中运行异步事件循环
# asyncio 是 Python 的异步 I/O 框架，隧道通信是异步的
import asyncio
# 导入 multiprocessing 模块，用于创建子进程和进程间通信队列
import multiprocessing

# 从自定义 driver/connect.py 模块导入设备连接相关函数
from driver import connect

# =============================================================================
# tunnel_proc() - 隧道子进程的目标函数
# 参数：
#   queue - multiprocessing.Queue，用于将隧道地址传回主进程
#
# 这个函数运行在子进程中：
#   1. 通过 get_serverrsd() 获取远程服务发现对象
#   2. 启动 asyncio 事件循环，建立并维持 TCP 隧道
# =============================================================================
def tunnel_proc(queue: multiprocessing.Queue):
    # 获取 RSD（RemoteServiceDiscovery，远程服务发现）对象
    # RSD 用于发现设备上的远程服务，是建立隧道的前置步骤
    server_rsd = connect.get_serverrsd()

    # asyncio.run() 创建一个异步事件循环，运行 tunnel() 协程直到完成
    # connect.tunnel() 是异步函数（async def），建立并维持 TCP 隧道
    asyncio.run(connect.tunnel(server_rsd, queue))


# =============================================================================
# tunnel() - 启动隧道的主函数（在主进程中调用）
# 返回值：元组 (process, address, port)
#   process  - 子进程对象，用于后续终止
#   address  - 隧道本地地址（通常是 127.0.0.1）
#   port     - 隧道本地端口
# =============================================================================
def tunnel():
    # 创建一个进程安全的队列，用于子进程向主进程传递数据
    queue = multiprocessing.Queue()

    # 创建一个子进程，目标函数是 tunnel_proc
    # args=(queue,) 将队列作为参数传递给子进程
    process = multiprocessing.Process(target=tunnel_proc, args=(queue,))

    # 启动子进程：子进程开始执行 tunnel_proc(queue)
    process.start()

    # 阻塞等待，直到子进程通过队列发送隧道地址和端口
    # queue.get() 会一直等，直到收到数据
    address, port = queue.get()

    # 返回三个值给调用者（main.py 中的 main()）
    return process, address, port
