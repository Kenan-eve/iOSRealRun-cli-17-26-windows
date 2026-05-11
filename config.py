# =============================================================================
# config.py - 配置文件读取模块
# 职责：读取 config.yaml 文件，将配置项转为 Python 对象的属性
# =============================================================================

# 导入 yaml 库（PyYAML），用于解析 YAML 格式的配置文件
import os
import sys
import yaml

# =============================================================================
# Config 类 - 配置对象
# 通过动态属性机制，将 YAML 文件中的每个配置项绑定为对象的属性
#
# 例如 config.yaml 中有：
#   v: 4.2
#   routeConfig: "YQroute.txt"
# 则可直接通过 config.v 获取 4.2，config.routeConfig 获取 "YQroute.txt"
# =============================================================================
class Config:
    def __init__(self):
        # 打开 config.yaml 文件，'r' 表示只读模式
        if getattr(sys, 'frozen', False):
            config_path = os.path.join(os.path.dirname(sys.executable), "config.yaml")
        else:
            config_path = "config.yaml"
        with open(config_path, 'r') as f:
            # yaml.safe_load() 安全解析 YAML 文件，返回一个 Python 字典
            # 例如返回：{"v": 4.2, "routeConfig": "YQroute.txt"}
            config = yaml.safe_load(f)

        # 遍历字典中的每一项
        # i 是键名（如 "v"），config[i] 是值（如 4.2）
        for i in config:
            # setattr() 动态给 self 对象设置属性
            # 例如 setattr(self, "v", 4.2) 等价于 self.v = 4.2
            # 这样就不用手写每一行属性赋值，新增配置项时自动生效
            setattr(self, i, config[i])


# 创建全局唯一的 Config 实例，其他模块通过 config.config 访问配置
# 例如：config.config.v 获取速度，config.config.routeConfig 获取路线文件名
config = Config()
