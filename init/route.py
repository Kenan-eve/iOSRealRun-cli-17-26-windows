# =============================================================================
# init/route.py - 路线读取模块
# 职责：从配置指定的路线文件中读取坐标数据
# =============================================================================

# 导入 config 模块，获取配置文件中的 routeConfig 值（路线文件名）
import os
import sys
import config

# 导入自定义的 util/route.py 模块，使用其中的 parse_route() 函数解析路线文件
from util import route

# =============================================================================
# get_route() - 读取并解析路线文件
# 返回值：坐标列表，每个元素是 {"lat": 纬度, "lng": 经度} 的字典
# =============================================================================
def get_route():
    # 打开路线文件，文件名从 config.yaml 的 routeConfig 字段获取
    # 'r' 表示只读模式，with 语句确保文件使用完后自动关闭
    if getattr(sys, 'frozen', False):
        route_path = os.path.join(os.path.dirname(sys.executable), config.config.routeConfig)
    else:
        route_path = config.config.routeConfig
    with open(route_path) as myFile:
        # 读取整个文件内容（一个半结构化的 JSON 坐标列表字符串）
        # 然后调用 parse_route() 将其解析为 Python 列表
        loc = route.parse_route(myFile.read())

    # 返回解析后的坐标列表
    return loc
