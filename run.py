# =============================================================================
# run.py - 核心算法与运行模块
# 职责：
#   1. bd09Towgs84()   - 百度 BD-09 坐标系转换为 WGS-84 坐标系
#   2. geodistance()   - 计算两个坐标间的测地距离（地球表面最短路径距离）
#   3. smooth()        - sin² 平滑函数，用于随机扰动中平滑过渡
#   4. randLoc()       - 给路线坐标添加随机横向偏移，模拟真实 GPS 噪声
#   5. fixLockT()      - 在路线航点之间插值，确保匀速运动
#   6. run1()          - 单次路线执行：插值 → 扰动 → 逐点发送定位
#   7. run()           - 无限循环执行路线，每圈随机调整速度
# =============================================================================

# 导入 math 模块，用于三角函数、平方根等数学运算
import math
# 导入 time 模块，用于获取时间戳和精确延时
import time
# 导入 random 模块，用于生成随机数（速度微调、扰动幅度等）
import random

# 从 geopy 库导入 geodesic 函数
# geodesic() 基于 WGS-84 椭球模型计算两个经纬度之间的地表最短距离（单位：米）
# 比简单的球面勾股定理更精确
from geopy.distance import geodesic

# 导入自定义的定位模拟模块，用于实际设置/清除设备定位
from driver import location

# =============================================================================
# bd09Towgs84() - BD-09（百度坐标系）转 WGS-84（GPS 标准坐标系）
# 参数：position - 字典 {"lng": 经度, "lat": 纬度}，使用 BD-09 坐标系
# 返回值：字典 {"lng": 经度, "lat": 纬度}，使用 WGS-84 坐标系
#
# 为什么需要转换？
#   - 百度地图取点使用 BD-09（百度坐标系），是中国特有的加密坐标系
#   - iOS 设备使用标准的 WGS-84 坐标系（GPS 全球定位系统使用的坐标系）
#   - 同一地点在这两个坐标系下的坐标值不一样，偏差可达几十到几百米
#   - 如果直接用百度坐标发送给 iOS，位置会严重偏离
#
# 转换流程：BD-09 → GCJ-02 → WGS-84
#   BD-09：百度在国测局 GCJ-02 基础上再次加密的坐标系
#   GCJ-02：中国国家测绘局制定的加密坐标系（又称"火星坐标系"）
#   WGS-84：全球标准 GPS 坐标系
# =============================================================================
def bd09Towgs84(position):
    # 创建空字典存放转换后的 WGS-84 坐标
    wgs_p = {}

    # ---------- 常量定义 ----------
    # x_pi: 百度坐标系专用的圆周率偏移常数
    x_pi = 3.14159265358979324 * 3000.0 / 180.0
    # pi: 标准圆周率 π
    pi = 3.141592653589793238462643383
    # a: WGS-84 椭球模型的长半轴（地球赤道半径，单位：米）
    a = 6378245.0
    # ee: WGS-84 椭球模型的第一偏心率平方（描述地球"扁"的程度）
    ee = 0.00669342162296594323

    # ---------- 内部辅助函数 ----------
    # transform_lat() - GCJ-02 纬度偏移的非线性变换
    # 这是国测局加密算法的核心，包含多个正弦/余弦项
    # x, y 是相对于 105°E, 35°N 的偏移量（中国大地原点附近）
    def transform_lat(x, y):
        # 基础线性偏移
        ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        # 大量正弦项叠加，频率和幅度各不相同，形成复杂的非线性偏移网格
        # 这使得 GCJ-02 和 WGS-84 之间的偏差在地图上呈网格状分布
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * pi) + 40.0 * math.sin(y / 3.0 * pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * pi) + 320 * math.sin(y * pi / 30.0)) * 2.0 / 3.0
        return ret

    # transform_lon() - GCJ-02 经度偏移的非线性变换
    def transform_lon(x, y):
        ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * pi) + 20.0 * math.sin(2.0 * x * pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * pi) + 40.0 * math.sin(x / 3.0 * pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * pi) + 300.0 * math.sin(x / 30.0 * pi)) * 2.0 / 3.0
        return ret

    # ========== 第一步：BD-09 → GCJ-02 ==========
    # 百度坐标系可以理解为在 GCJ-02 基础上增加了一个小的极坐标偏移
    # x, y 是减去一个常量偏移后的经纬度（约 0.006 度）
    x = position['lng'] - 0.0065  # 经度减去百度偏移常数
    y = position['lat'] - 0.006    # 纬度减去百度偏移常数
    # 计算极坐标下的半径 z（对应百度加密的径向偏移量）
    z = math.sqrt(x * x + y * y) - 0.00002 * math.sin(y * x_pi)
    # 计算极坐标下的角度 theta（对应百度加密的角度偏移量）
    theta = math.atan2(y, x) - 0.000003 * math.cos(x * x_pi)

    # 通过极坐标反解，得到 GCJ-02 坐标
    gcj_lng = z * math.cos(theta)  # GCJ-02 经度
    gcj_lat = z * math.sin(theta)  # GCJ-02 纬度

    # ========== 第二步：GCJ-02 → WGS-84 ==========
    # 计算该点在 GCJ-02 下的非线性偏移量
    # d_lat 是 GCJ-02 相对于 WGS-84 的纬度偏移
    d_lat = transform_lat(gcj_lng - 105.0, gcj_lat - 35.0)
    # d_lng 是 GCJ-02 相对于 WGS-84 的经度偏移
    d_lng = transform_lon(gcj_lng - 105.0, gcj_lat - 35.0)

    # 将弧度格式的纬度用于后续计算
    rad_lat = gcj_lat / 180.0 * pi  # 纬度转为弧度
    # magic 是椭球校正因子，用于调整不同纬度下经度偏移的实际距离
    magic = math.sin(rad_lat)       # 纬度的正弦值
    magic = 1 - ee * magic * magic  # 椭球校正公式
    sqrt_magic = math.sqrt(magic)   # 平方根，用于后续除法

    # 将度单位的偏移量转换为实际的距离偏移（再转回度）
    # 这里利用了 WGS-84 椭球的几何关系：
    #   经度偏移的距离 = d_lng * 180 / (π * a * cos(lat) / sqrt_magic)
    #   纬度偏移的距离 = d_lat * 180 / (π * a * (1-ee) / (magic * sqrt_magic))
    d_lng = (d_lng * 180.0) / (a / sqrt_magic * math.cos(rad_lat) * pi)
    d_lat = (d_lat * 180.0) / (a * (1 - ee) / (magic * sqrt_magic) * pi)

    # WGS-84 = GCJ-02 加上反向偏移
    # 公式推导：WGS-84 = GCJ-02 - (GCJ-02 - WGS-84) ≈ GCJ-02 - d
    # 这里用 gcj_lat*2 - gcj_lat - d_lat 等价于 gcj_lat - d_lat
    wgs_p["lat"] = gcj_lat * 2 - gcj_lat - d_lat
    wgs_p["lng"] = gcj_lng * 2 - gcj_lng - d_lng

    # 返回 WGS-84 坐标
    return wgs_p


# =============================================================================
# geodistance() - 计算两个坐标之间的测地距离
# 参数：p1, p2 - 坐标字典 {"lat": 纬度, "lng": 经度}
# 返回值：两点间的距离，单位：米
# =============================================================================
def geodistance(p1, p2):
    # geodesic() 使用 WGS-84 椭球模型，计算地球表面两点间的最短路径长度
    # 第一个参数是 (lat, lng) 元组，第二个参数也是 (lat, lng) 元组
    # .m 属性返回距离的米数
    return geodesic((p1["lat"], p1["lng"]), (p2["lat"], p2["lng"])).m


# =============================================================================
# smooth() - sin² 平滑函数
# 参数：
#   start - 区间起始索引
#   end   - 区间结束索引
#   i     - 当前位置索引
# 返回值：0.0 ~ 1.0 之间的平滑系数
#
# 原理：
#   将线性位置映射到 [0, π] 区间，然后计算 sin²
#   sin²(0) = 0，sin²(π) = 0，sin²(π/2) = 1
#   形状是一个平滑的"鼓包"，在两端为 0，中间为 1
#   这样随机偏移在段边界处逐渐减弱到 0，避免路径跳跃
# =============================================================================
def smooth(start, end, i):
    # 将 i 从 [start, end] 线性映射到 [0, π]
    # (i-start)/(end-start) → 0 到 1 之间
    # 再乘以 π → 0 到 π 之间
    i = (i - start) / (end - start) * math.pi
    # 返回 sin² 值，范围 [0, 1]
    return math.sin(i) ** 2


# =============================================================================
# randLoc() - 给路线添加随机横向偏移
# 参数：
#   loc - 原始坐标列表
#   d   - 最大偏移量（度），默认 0.000025 度 ≈ 2.8 米
#   n   - 分段数，默认 5 段
# 返回值：添加了随机偏移的新坐标列表
#
# 为什么需要随机偏移？
#   真实的 GPS 轨迹不会完全沿着一条直线，会有随机的左右摆动
#   如果坐标完全在一条直线上匀速移动，看起来就像机器人，容易被检测
#   加入随机偏移后轨迹更自然
#
# 算法思路：
#   1. 计算所有坐标的几何中心
#   2. 将路线分成 n 段，每段生成一个随机偏移量
#   3. 偏移方向是从中心向外辐射的横向方向
#   4. 使用平滑函数让段内的偏移平滑过渡
# =============================================================================
def randLoc(loc: list, d=0.000025, n=5):
    # 深拷贝原坐标列表
    # loc 的元素是字典 {"lat": xxx, "lng": xxx}
    # i.copy() 创建每个字典的浅拷贝（对只有两个键的小字典够用）
    result = []
    for i in loc:
        result.append(i.copy())

    # 计算所有坐标的几何中心（所有点经纬度的平均值）
    center = {"lat": 0, "lng": 0}
    for i in result:
        center["lat"] += i["lat"]  # 累加所有纬度
        center["lng"] += i["lng"]  # 累加所有经度
    center["lat"] /= len(result)   # 纬度平均值
    center["lng"] /= len(result)   # 经度平均值

    # 用当前时间作为随机数种子，确保每次运行结果不同
    random.seed(time.time())

    # 将路线分为 n 段，每段独立生成随机偏移
    # 例如 n=5, len=100: 段 0→[0,20), 段 1→[20,40), ... 段 4→[80,100)
    for i in range(n):
        # 计算当前段的起始和结束索引（最后一段没用到上面的逻辑，由后续代码处理）
        start = int(i * len(result) / n)
        end = int((i + 1) * len(result) / n)

        # 生成当前段的随机偏移量
        # (2*random.random()-1) 生成 [-1, 1) 之间的随机数
        # 乘以 d 后得到 [-0.000025, 0.000025) 度的偏移
        offset = (2 * random.random() - 1) * d

        # 遍历当前段内的每个坐标
        for j in range(start, end):
            # 计算当前点相对于中心的方向向量长度
            # sqrt((x1-x0)² + (y1-y0)²) = 该点到中心的距离
            distance = math.sqrt(
                (result[j]["lat"] - center["lat"]) ** 2 +
                (result[j]["lng"] - center["lng"]) ** 2
            )
            # 如果恰好在中心点上（距离为 0），跳过以避免除零错误
            if 0 == distance:
                continue
            # 沿径向方向施加偏移
            # (result[j]["lat"]-center["lat"]) / distance = 单位方向向量的纬度分量
            # offset * smooth(...) = 带平滑的偏移量
            # 偏移量 × 单位方向 = 该点的实际偏移
            result[j]["lat"] += (result[j]["lat"] - center["lat"]) / distance * offset * smooth(start, end, j)
            result[j]["lng"] += (result[j]["lng"] - center["lng"]) / distance * offset * smooth(start, end, j)

    # 处理最后一段（从上一段的 end 到列表末尾）
    # 这里用的 start 是上一轮循环最后一次迭代的 start（即最后一个分段的起始索引）
    start = int(i * len(result) / n)
    end = len(result)  # 最后一段到列表末尾
    offset = (2 * random.random() - 1) * d
    for j in range(start, end):
        distance = math.sqrt(
            (result[j]["lat"] - center["lat"]) ** 2 +
            (result[j]["lng"] - center["lng"]) ** 2
        )
        if 0 == distance:
            continue
        result[j]["lat"] += (result[j]["lat"] - center["lat"]) / distance * offset * smooth(start, end, j)
        result[j]["lng"] += (result[j]["lng"] - center["lng"]) / distance * offset * smooth(start, end, j)

    # 返回扰动后的坐标列表
    return result


# =============================================================================
# fixLockT() - 路线插值函数
# 参数：
#   loc - 原始航点坐标列表
#   v   - 移动速度（m/s）
#   dt  - 时间间隔（秒），默认 0.2s，即每秒发送 5 次定位
# 返回值：插值后的密集坐标列表
#
# 为什么需要插值？
#   路线文件通常只有几个到几十个航点，距离间隔较大
#   如果直接在这些航点之间跳变，轨迹会非常不自然（瞬移）
#   插值后每隔 0.2 秒有一个定位点，模拟连续行走
#
# 算法：
#   1. 计算每段相邻航点间的距离
#   2. 根据速度算出每段所需的时间
#   3. 以 dt 为步长在线段上线性插值
#   4. 最后一段从最后一个航点回到第一个（形成闭环）
# =============================================================================
def fixLockT(loc: list, v, dt):
    # 存放插值结果的列表
    fixedLoc = []
    # t 是当前累计时间（从起点开始的秒数）
    t = 0
    # T 是每段到达时间数组：T[i] 表示到达第 i 个航点的累计时间
    T = []

    # ---- 第一段：从 loc[0] 到 loc[1] ----
    # 计算 loc[0] → loc[1] 的距离除以速度 = 第一段的行程时间
    T.append(geodistance(loc[1], loc[0]) / v)

    # 复制航点的经纬度（避免修改原数据）
    a = loc[0].copy()  # 起点
    b = loc[1].copy()  # 终点
    # j 是步数计数器，从 0 开始
    j = 0

    # 在第一段的行程时间内，以 dt 为间隔生成插值点
    while t < T[0]:
        # 线性插值公式：
        #   当前纬度 = 起点纬度 + 步数 × (终点纬度 - 起点纬度) / 总步数
        #   其中总步数 = max(1, int(T[0]/dt))，确保除数至少为 1
        xa = a["lat"] + j * (b["lat"] - a["lat"]) / (max(1, int(T[0] / dt)))
        xb = a["lng"] + j * (b["lng"] - a["lng"]) / (max(1, int(T[0] / dt)))
        # 将插值点加入结果列表
        fixedLoc.append({"lat": xa, "lng": xb})
        # 步数 +1
        j += 1
        # 累计时间 +dt
        t += dt

    # ---- 后续各段：从 loc[1] 到 loc[-1]，最后一段回到 loc[0] ----
    # range(1, len(loc)) 遍历除第一个外的所有航点
    for i in range(1, len(loc)):
        # 计算当前段（loc[i] → loc[(i+1)%len(loc)]）的行程时间
        # (i+1)%len(loc) 取模运算：
        #   当 i 不是最后一个时，取 loc[i+1]
        #   当 i 是最后一个时，取 loc[0]（回到起点，形成闭环）
        T.append(geodistance(loc[(i + 1) % len(loc)], loc[i]) / v + T[-1])

        a = loc[i].copy()                                        # 当前段起点
        b = loc[(i + 1) % len(loc)].copy()                       # 当前段终点
        j = 0                                                     # 重置步数

        # 在当前段的时间内生成插值点
        while t < T[i]:
            # 当前段的持续时间为 T[i] - T[i-1]
            # 总步数 = 段持续时间 / dt
            xa = a["lat"] + j * (b["lat"] - a["lat"]) / (max(1, int((T[i] - T[i - 1]) / dt)))
            xb = a["lng"] + j * (b["lng"] - a["lng"]) / (max(1, int((T[i] - T[i - 1]) / dt)))
            fixedLoc.append({"lat": xa, "lng": xb})
            j += 1
            t += dt

    # 返回插值后的密集坐标列表
    return fixedLoc


# =============================================================================
# run1() - 单次路线执行
# 参数：
#   dvt - DvtSecureSocketProxyService 实例，设备连接
#   loc - 原始航点坐标列表
#   v   - 移动速度（m/s）
#   dt  - 发送定位的时间间隔（秒），默认 0.2s
#
# 执行流程：
#   1. 插值生成密集坐标
#   2. 添加随机扰动
#   3. 逐个坐标转换并发送到设备
# =============================================================================
def run1(dvt, loc: list, v, dt=0.2):
    # ---- 第一步：路线插值 ----
    # 将稀疏的航点列表变成每隔约 0.2 秒一个坐标的密集列表
    fixedLoc = fixLockT(loc, v, dt)

    # ---- 第二步：添加随机扰动 ----
    # 随机选择分段数（5~9），让每圈的路扰动模式不同
    nList = (5, 6, 7, 8, 9)
    n = nList[random.randint(0, len(nList) - 1)]  # 随机选一个分段数
    # 在插值后的坐标上添加随机横向偏移
    fixedLoc = randLoc(fixedLoc, n=n)

    # ---- 第三步：逐个坐标发送 ----
    # 记录当前时间，用于控制发送间隔
    clock = time.time()
    for i in fixedLoc:
        # 将百度坐标 (BD-09) 转换为国际标准坐标 (WGS-84)，然后发送给设备
        # **kwargs 展开字典：bd09Towgs84(i) 返回 {"lat": ..., "lng": ...}
        # 等价于 set_location(dvt, lat=..., lng=...)
        location.set_location(dvt, **bd09Towgs84(i))

        # 忙等待：如果距离上次发送还不到 dt 秒，就一直循环等待
        # 这确保了每个定位点按固定频率发送，模拟匀速运动
        while time.time() - clock < dt:
            pass  # 不做任何事，纯粹等待时间流逝
        # 重置时钟，准备下一个定位点
        clock = time.time()


# =============================================================================
# run() - 无限循环执行路线
# 参数：
#   dvt - DvtSecureSocketProxyService 实例
#   loc - 原始航点坐标列表
#   v   - 基准速度（m/s）
#   d   - 速度随机变化范围（m/s），默认 15
#
# 每圈执行前会在基准速度基础上随机微调：
#   vRand = 1000 / (1000/v - (2*random-1)*d)
#   这个公式让速度在 v 附近上下波动约 ±d 的范围
# =============================================================================
def run(dvt, loc: list, v, d=15):
    # 用当前时间初始化随机数生成器
    random.seed(time.time())

    # 无限循环：不断执行路线
    while True:
        # 在基准速度基础上加随机波动
        # 公式原理：
        #   v = 距离/时间，即 v=1/(1/v) 的形式
        #   在分母 (1/v) 上加减一个随机量，实现速度的非对称微调
        #   1000 是放大因子，避免浮点精度问题
        #   例如 v=4.2, d=15：
        #     1/v ≈ 0.238，随机调整 ±0.015（即 d/1000）
        #     调整后的 v ≈ 1000/(0.238±0.015)
        vRand = 1000 / (1000 / v - (2 * random.random() - 1) * d)

        # 执行一圈路线
        run1(dvt, loc, vRand)

        # 一圈跑完，打印提示
        print("跑完一圈了")
