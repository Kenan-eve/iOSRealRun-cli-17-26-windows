# =============================================================================
# driver/location.py - 定位模拟模块
# 职责：封装 pymobiledevice3 的 LocationSimulation 类，提供简洁的设置/清除定位接口
# =============================================================================

# 从 pymobiledevice3 库导入 LocationSimulation 类
# 这个类通过 DVT 服务与 iOS 设备通信，可以设置和清除模拟位置
from pymobiledevice3.cli.developer import LocationSimulation

# =============================================================================
# set_location() - 设置设备的模拟定位
# 参数：
#   dvt - DvtSecureSocketProxyService 实例，已建立的设备安全连接
#   lat - 纬度（WGS-84 坐标系），float 类型，如 30.27049
#   lng - 经度（WGS-84 坐标系），float 类型，如 120.13070
# =============================================================================
def set_location(dvt, lat: float, lng: float):
    # 创建 LocationSimulation 对象，传入 dvt 连接
    # 然后调用 .set(lat, lng) 将设备的 GPS 定位设置为指定坐标
    LocationSimulation(dvt).set(lat, lng)


# =============================================================================
# clear_location() - 清除模拟定位，恢复设备的真实 GPS 定位
# 参数：
#   dvt - DvtSecureSocketProxyService 实例
# 重要：程序退出前必须调用此函数，否则设备会一直停留在虚假位置
# =============================================================================
def clear_location(dvt):
    # 创建 LocationSimulation 对象，调用 .clear() 方法
    # 这会通知设备停止使用模拟位置，恢复真实的 GPS 数据
    LocationSimulation(dvt).clear()
