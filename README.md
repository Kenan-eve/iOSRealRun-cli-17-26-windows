# iOSRealRun-cli-17 二次开发版

本项目基于 [iOSRealRun/iOSRealRun-cli-17](https://github.com/iOSRealRun/iOSRealRun-cli-17) 二次开发，用于在 iOS 17 及以上设备上通过 USB 隧道模拟 GPS 跑步或行走轨迹。路线文件使用 BD-09 百度坐标，程序会自动转换为 iOS 使用的 WGS-84 坐标，并按配置速度循环发送定位。

## 主要改动

- 当前版本支持到 iOS 26.4.2。
- Windows 发行版已打包运行环境。通常只需要解压后以管理员身份运行 `iOSRealRun.exe`，不需要手动配置 Python 环境。
- Windows 电脑可能仍需安装 iTunes 或 Apple 设备驱动，以便系统能识别 iPhone/iPad。
- 默认示例路线使用 `HNroute.txt`，配置文件中已指向该文件。

## 免责声明

本项目仅用于学习、测试和个人设备调试。请勿用于违反应用服务条款、平台规则、法律法规或影响他人权益的用途。使用本项目造成的账号、设备或数据风险由使用者自行承担。

## 快速使用

### Windows 发行版

不想配置 Python 环境的用户，建议直接下载 Windows 发行版压缩包：

- [下载 iOSRealRun.zip](https://github.com/Kenan-eve/iOSRealRun-cli-17-windows/releases/download/v1.0.0/iOSRealRun.zip)
- [查看 v1.0.0 Release 页面](https://github.com/Kenan-eve/iOSRealRun-cli-17-windows/releases/tag/v1.0.0)

使用步骤：

1. 下载 `iOSRealRun.zip`，解压到一个普通英文路径目录，例如 `D:\iOSRealRun`。
2. 如 Windows 无法识别设备，请先安装 iTunes，或安装 Apple Mobile Device USB Driver。
3. 用数据线连接 iPhone/iPad，保持设备解锁，并在设备上点击“信任此电脑”。
4. 在设备上开启开发者模式：设置 → 隐私与安全性 → 开发者模式。开启后需要重启设备并输入密码确认。
5. 如需修改路线或速度，先编辑解压目录里的 `config.yaml` 和路线 `.txt` 文件。默认路线为 `HNroute.txt`，路线配置方法见下方“如何配置跑步轨迹”。
6. 右键 `iOSRealRun.exe`，选择“以管理员身份运行”。
7. 程序启动后会循环模拟路线，按 `Ctrl + C` 正常退出。

第一次使用时如果报错，通常是设备连接、信任状态或 Apple 驱动尚未稳定。可以反复尝试以下操作：

- 重新插拔手机数据线。
- 解锁手机后重新点击信任此电脑。
- 关闭程序后重新以管理员身份运行。
- 重启手机或电脑后再试。

### 从源码运行

```bash
pip install -r requirements.txt
python main.py
```

Windows 需要管理员终端运行；macOS 需要 `sudo python3 main.py`。

## 配置文件

`config.yaml` 控制速度和路线文件：

```yaml
v: 4.2
routeConfig: "HNroute.txt"
libimobiledeviceDir: "libimobiledevice"
imageDir: "DeveloperDiskImage"
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `v` | 模拟移动速度，单位 m/s。`4.2` 约等于 15.1 km/h。 |
| `routeConfig` | 路线文件名，文件需要放在程序同一目录。发行版默认使用 `HNroute.txt`。 |
| `libimobiledeviceDir` | 兼容原项目保留字段。 |
| `imageDir` | 兼容原项目保留字段。 |

## 如何配置跑步轨迹

路线文件是一个纯文本文件，内容为按顺序排列的 BD-09 坐标点。每个点包含 `lng` 经度和 `lat` 纬度，点与点之间用英文逗号分隔，不需要在最外层添加方括号。

示例：

```json
{"lng":"120.7335575167566","lat":"30.52802386594508"},{"lng":"120.7335664998117","lat":"30.527949984828833"},{"lng":"120.73357997439435","lat":"30.527887769107984"}
```

推荐配置步骤：

1. 打开可获取百度 BD-09 坐标的地图取点工具，例如百度地图坐标拾取工具，或路线生成工具 `https://fakerun.myth.cx/`。
2. 按跑步方向依次点击路线点。点越密，转弯越平滑；直线段可以少点，弯道建议多点。
3. 导出或复制坐标列表，确保每个点形如 `{"lng":"经度","lat":"纬度"}`。
4. 新建一个 `.txt` 路线文件，例如 `myroute.txt`，把坐标列表粘贴进去。
5. 修改 `config.yaml`：

```yaml
routeConfig: "myroute.txt"
```

6. 保存后重新运行程序。

注意事项：

- 坐标必须是 BD-09 百度坐标，不要直接使用 WGS-84 或 GCJ-02。
- 文件名大小写建议与 `config.yaml` 完全一致，方便在不同系统上使用。
- 程序会把最后一个点自动连接回第一个点，形成闭环路线。
- 路线不要跨越过远距离，否则插值时间会很长，设备位置变化也会不自然。

## 停止和恢复定位

请务必使用 `Ctrl + C` 正常退出。程序退出前会调用清除模拟定位逻辑，让设备恢复真实定位。直接关闭窗口、强制结束进程或拔线可能导致设备短时间保持模拟定位；如发生这种情况，重启手机通常可以恢复。

## 常见问题

### 找不到设备

- 确认只连接了一台 iOS 设备。
- 确认手机已解锁并信任此电脑。
- Windows 确认已安装 iTunes 或 Apple Mobile Device USB Driver。
- 重新插拔数据线，或换一条支持数据传输的线。

### 开发者模式未开启

到设备上打开：设置 → 隐私与安全性 → 开发者模式。开启后按系统提示重启设备并输入密码确认。

### 第一次启动失败

首次建立 USB 隧道时可能不稳定，尤其是刚安装驱动或刚开启开发者模式后。建议重新插拔数据线、重启程序，多尝试几次。

### 速度如何换算

速度单位是 m/s，常用换算如下：

| m/s | km/h | 配速约 |
| --- | --- | --- |
| `2.8` | 10.1 | 5'57"/km |
| `3.3` | 11.9 | 5'03"/km |
| `4.2` | 15.1 | 3'58"/km |

## 项目结构

```text
main.py          # 入口：初始化、隧道、路线读取、运行循环
config.py        # 读取 config.yaml
config.yaml      # 速度和路线配置
run.py           # 坐标转换、路线插值、随机扰动、定位发送
driver/
  connect.py     # USB 连接、开发者模式检查、隧道辅助
  location.py    # 定位模拟封装
init/
  init.py        # 管理员/root、系统版本、开发者模式检查
  tunnel.py      # 子进程中启动隧道
  route.py       # 读取路线文件
util/
  route.py       # 解析坐标文本
HNroute.txt      # 默认示例路线
```

## 构建发行版

Windows 下可运行：

```bat
build.bat
```

构建完成后会生成：

- `dist/iOSRealRun/iOSRealRun.exe`
- `iOSRealRun.zip`

发行版压缩包会包含 `config.yaml`、`HNroute.txt`、`README.md` 和 `LICENSE`。

## License

本项目沿用原项目许可证，详见 [LICENSE](LICENSE)。
