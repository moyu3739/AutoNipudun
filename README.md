# AutoNipudun 自动充电系统

通过 Python 脚本为尼普顿设备的指定端口开启充电，支持按目标日期执行、命令行立即执行，以及抓包获取登录所需的 `JSESSIONID`。

## 安装依赖

使用 Python 3.10 或更高版本，在仓库根目录执行：

```bash
python -m pip install -r requirements.txt
```

下文命令均在仓库根目录执行。

## 项目文件

| 文件 | 用途 |
| --- | --- |
| `src/AutoNipudun.py` | 按北京时间检查目标日期，日期匹配时发起充电请求 |
| `src/anpd.py` | 通过命令行立即发起充电请求，不检查目标日期 |
| `SniffJsessionID.py` | 监听与指定服务器的 TCP 通信，输出其中的明文 `JSESSIONID` |
| `SniffJsessionID.bat` | Windows 下启动抓包脚本的快捷入口 |
| `.github/workflows/auto_nipudun.yml` | 通过 GitHub Actions 运行按日期充电的脚本 |

## 获取 JSESSIONID

```bash
python SniffJsessionID.py
```

Windows 下也可以运行 `SniffJsessionID.bat`。脚本显示“开始解析 jsessionid ...”后，在能够被当前计算机捕获流量的客户端中访问或操作尼普顿充电页面；捕获到 `JSESSIONID` 后会逐个输出其值，按 `Ctrl+C` 停止。

- 脚本可能重复输出同一个值；配置时只填写值本身，不包含 `JSESSIONID=`。
- 脚本只能解析当前抓包环境中可见的明文通信；如果无法启动抓包，请检查抓包驱动及运行权限。

## 命令行立即充电

`src/anpd.py` 启动后立即尝试充电，**不校验目标日期**：

```bash
python src/anpd.py --dev_addr "5055xxxx" --dev_port "01" --cookie_jsessionid "你的JSESSIONID"
```

设备地址按实际设备填写；端口使用两位字符串，1–9 号端口需补零，例如 `01`、`09`。

| 参数 | 说明 | 默认值 |
| --- | --- | --- |
| `--dev_addr` | 设备地址 | 从环境变量或配置文件读取 |
| `--dev_port` | 设备端口 | 从环境变量或配置文件读取 |
| `--cookie_jsessionid` | 登录后的 JSESSIONID 值 | 从环境变量或配置文件读取 |
| `--max_attempt` | 最大尝试次数 | `20` |
| `--interval` | 失败后两次尝试之间的间隔，单位为秒 | `60` |
| `--config` | 配置文件路径 | `src/config.json` |

三个连接参数分别按“命令行参数 → 对应环境变量 → 配置文件”的顺序取值；仍有缺失时会报错退出。可通过 `python src/anpd.py --help` 查看帮助。

例如，最多尝试 3 次，每次失败后间隔 30 秒：

```bash
python src/anpd.py --dev_addr "5055xxxx" --dev_port "01" --cookie_jsessionid "你的JSESSIONID" --max_attempt 3 --interval 30
```

充电成功时退出码为 `0`，所有尝试均失败时退出码为 `1`；单次请求超时为 30 秒。

## 按目标日期充电

### GitHub Actions

1. Fork 本仓库到你的 GitHub 账号。
2. 在仓库的 **Settings → Secrets and variables → Actions** 中添加以下配置：

   | 类型 | 名称 | 说明 |
   | --- | --- | --- |
   | Variable | `DEV_ADDR` | 设备地址，按实际设备填写 |
   | Variable | `DEV_PORT` | 两位设备端口，例如 `01` |
   | Variable | `TARGET_DATE` | 目标执行日期，格式为 `YYYY-MM-DD`，按北京时间判断 |
   | Secret | `COOKIE_JSESSIONID` | 登录后的 JSESSIONID 值 |

3. 在 **Actions** 页面启用工作流，并检查配置后运行。

当前工作流支持以下触发方式：

- 定时触发：计划每天**北京时间 03:01** 运行（UTC 19:01，cron 为 `01 19 * * *`）。
- 手动触发：在 Actions 页面选择“自动执行充电”工作流，点击 **Run workflow**。
- Push 触发：向 `trigger` 分支推送代码。

以上方式都运行 `src/AutoNipudun.py`，仅在运行时的北京时间日期等于 `TARGET_DATE` 时尝试充电；手动或 Push 触发也不会跳过日期检查。若需立即充电，请使用 `src/anpd.py`。

### 本地运行

可以完整设置四个环境变量。PowerShell 示例：

```powershell
$env:DEV_ADDR = "5055xxxx"
$env:DEV_PORT = "01"
$env:COOKIE_JSESSIONID = "你的JSESSIONID"
$env:TARGET_DATE = "2026-12-05"
python src/AutoNipudun.py
```

Bash 示例：

```bash
export DEV_ADDR="5055xxxx"
export DEV_PORT="01"
export COOKIE_JSESSIONID="你的JSESSIONID"
export TARGET_DATE="2026-12-05"
python src/AutoNipudun.py
```

将示例日期替换为实际计划执行的日期。本地脚本只检查启动时的日期，不会常驻等待目标日期到来。

也可以创建 `src/config.json`：

```json
{
  "dev_addr": "5055xxxx",
  "dev_port": "01",
  "cookie_jsessionid": "你的JSESSIONID",
  "target_date": "2026-12-05"
}
```

运行 `src/AutoNipudun.py` 时，请通过环境变量或配置文件完整提供四项配置，避免混用。日期匹配后，最多尝试 20 次，失败后等待 60 秒，成功后停止。

该配置文件也可供 `src/anpd.py` 使用，其中 `target_date` 会被忽略；通过 `--config` 可以指定其他配置文件路径。设备地址和端口请保留为 JSON 字符串，避免丢失前导零。

## 使用注意

- `JSESSIONID` 是登录凭据，运行日志会输出该值，请勿公开配置文件或未经脱敏的日志。
- 金额、区域及计费参数目前使用预设值，运行前请确认适用于你的设备和账户。
- 请检查日志中的充电结果，以“充电开启成功”确认操作成功。
