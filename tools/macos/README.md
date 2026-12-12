# 在 Mac 上使用云·绝区零一条龙

在 Apple Silicon Mac 上，打开「绝区零一条龙」就能用桌面界面配置和执行日常。需要从终端、HTTP 或 MCP 提交任务时，可另行启动本机服务。两种入口共用项目里的 Conda 环境、模型和账号配置。**已经装好的用户**可以直接看[打开界面和授权](#4-打开界面和授权)。

## 1. 确认基础环境

1. 打开国服「云·绝区零」客户端，登录一个账号，确认能手动进入游戏。游戏文字使用简体中文，控制方式使用前台键鼠。云游戏时长按客户端规则结算。
2. 打开「终端」，执行以下两行。第一行应显示 `arm64`，第二行应打印 `clang` 的路径。若第二行失败，运行 `xcode-select --install`，按系统提示装好 Command Line Tools 后重试。
3. 安装过程需要能访问 GitHub 及其 Releases、conda-forge 和 PyPI。已有原生 Conda 可复用其管理器。若由脚本自动安装 Miniforge，请选择完整路径中没有空格的源码目录，官方安装器要求其安装位置无空格。

实测系统为 macOS 26.0.1。此次安装的 Apple Silicon ONNX Runtime、NumPy 和 SciPy 预编译包标记的最低系统版本为 macOS 14。

```sh
uname -m
xcrun --find clang
```

### 浏览器能访问 GitHub，终端下载超时（可选）

如果浏览器通过你信任的代理联网，先在「系统设置 → 网络 → 当前网络 → 详细信息 → 代理」确认已启用手动「安全网页代理（HTTPS）」。在一个新终端窗口执行下面的命令，让 Git、curl、Conda 和 pip 的 HTTPS 下载沿用这个代理。

```sh
proxy_url=$(/usr/bin/python3 -c 'from urllib.request import getproxies_macosx_sysconf; print(getproxies_macosx_sysconf().get("https", ""))')
if [ -n "$proxy_url" ]; then
    export https_proxy="$proxy_url" HTTPS_PROXY="$proxy_url"
    export no_proxy="localhost,127.0.0.1,::1${no_proxy:+,$no_proxy}${NO_PROXY:+,$NO_PROXY}"
    export NO_PROXY="$no_proxy"
    git ls-remote --exit-code https://github.com/alibaba-miji/ZenlessZoneZero-OneDragon.git refs/heads/feat/macos-cloud-client
else
    echo '未找到手动 HTTPS 代理。请核对系统设置或向网络管理员取得代理配置。'
fi
```

看到提交号和 `refs/heads/feat/macos-cloud-client` 后，在**同一窗口**继续第 2、3 步。安装完成即可关闭窗口。设置只对该窗口及其子进程生效，访问本机服务会绕过代理。仅使用自动代理脚本（PAC）的网络需要向管理员取得适用于终端的代理地址。

## 2. 取得带 macOS 适配的源码

以下命令检出已包含 macOS 适配的分支，保存到 `~/Developer/ZenlessZoneZero-OneDragon`。克隆时请选择一个尚未使用的目录，每条命令成功后再执行下一条。

```sh
mkdir -p "$HOME/Developer"
cd "$HOME/Developer"
git clone --branch feat/macos-cloud-client https://github.com/alibaba-miji/ZenlessZoneZero-OneDragon.git
cd ZenlessZoneZero-OneDragon
```

已经检出这一分支的用户可以从第 3 步开始。后续命令均在项目根目录执行。把源码放在打算长期保留的位置，桌面应用会按这个绝对路径读取代码和环境。

## 3. 安装 Conda 环境、模型和桌面应用

```sh
tools/macos/setup.sh
```

脚本创建 `.install/macos/env`，安装 Python 依赖，校验并安装 OCR、闪光分类、零号空洞事件和迷失之地检测四组模型到 `assets/models/`，随后编译并签名桌面启动器。完整且摘要匹配的模型会直接复用。整个过程可在下载中断后重新执行。日常运行使用下面的启动命令即可，由启动器设置 Python 和 Qt 路径。

安装末尾会显示「桌面界面已安装」和完整路径。默认优先使用 `/Applications/绝区零一条龙.app`，该位置不可用时尝试 `~/Applications/绝区零一条龙.app`。需要指定安装位置时，可在安装命令后加 `--app-dir "$HOME/Applications"`。需要 pytest 等开发工具时，加 `--dev`。安装器另会输出本项目专用的 Qt 插件链接缓存目录，卸载时可以按第 8 步找回路径。

## 4. 打开界面和授权

1. 在 Finder 的「应用程序」里双击「绝区零一条龙」，或运行下面的第一条命令。首次启动时，等欢迎页的 5 秒倒计时结束，再点「确定」。若找不到应用，第二条命令会在 Finder 里选中实际安装的应用。
2. 在一条龙里打开 **设置 → 游戏设置 → 当前桌面应用的系统权限**，点「打开系统设置」。在 macOS **系统设置 → 隐私与安全性** 下分别为这份「绝区零一条龙」开启下表的权限。需要用加号指定应用时，选择上一步找到的实际 `.app`。
3. 回到游戏设置点「刷新」。如果系统要求「退出并重新打开」，按提示重启应用再检查。首次真正截取游戏画面时，macOS 还可能弹出独立的屏幕与音频访问确认框，即使权限卡已显示授权也要由用户确认。确认后，若任务显示暂停，点「继续」。若已结束，重新点击该任务的「运行」。

```sh
tools/macos/onedragon gui
open -R "$(cat .install/macos/gui-path)"
```

| 系统权限 | 用途和检查方式 |
| --- | --- |
| 辅助功能 | 识别游戏窗口并发送键鼠操作。权限卡的「辅助功能」和「模拟输入」均应显示已授权。 |
| 屏幕与系统音频录制 | 读取游戏画面。权限卡显示为「屏幕录制」。 |
| 输入监控 | 使用全局开始、暂停、停止快捷键以及界面录制按键。权限卡显示为「输入监控」。 |

**从旧版 Finder 快捷方式升级**时，先退出老窗口，用上面的 `gui` 命令打开新安装的实体应用。旧的终端、Python 或同名快捷方式可能已有授权，仍需在新窗口里按上述步骤核对。若某项持续显示未授权，可在对应系统设置里移除旧的一条龙条目，再用加号选中本项目当前的 `.app`，重新打开并刷新。

## 5. 在界面跑第一次日常

在左侧打开 **一条龙**，在「每日抽签」任务卡上点「运行」。首次可用它验证从云大厅入场、导航到日常、识别领取状态并回到大世界的整个过程。若当天尚未领取，这次会执行实际抽签。若已领取，可在日志中看到对应状态。要连跑，在同一页勾选需要的任务，再点击「开始」。体力相关任务会按界面内的体力计划执行。

运行时保持 Mac 已解锁，让云客户端窗口在前台。关闭需要用户确认的登录或购买提示后可以重试。服务可以处理云大厅、闲置断开、每日时长赠送及月卡到账提示。进入游戏前为排队或加载预留最多五分钟。多账号配置请选择当前实例并关闭强制登录。游戏失去前台焦点时，自动输入会暂停发送。战斗闪避使用画面识别。桌面启动和任务日志可在终端查看。

```sh
tail -f .install/macos/gui.log
```

## 6. 使用命令行和本地服务（可选）

只使用桌面界面可以跳过这一节。用终端启动后台任务时，先运行 `doctor` 检查**启动服务的终端宿主**能否找到云客户端、读取窗口和模拟输入。需要授权时，给实际使用的「终端」或其他终端宿主开对应权限，重新打开终端，再回到项目根目录。桌面应用的权限以其自身游戏设置里的结果为准。

```sh
tools/macos/onedragon doctor
tools/macos/onedragon start
tools/macos/onedragon status
tools/macos/onedragon apps
```

`start` 成功后提示「服务已就绪」。服务只监听本机回环地址 `127.0.0.1:23001`。MCP 客户端选择 Streamable HTTP 并填写 `http://127.0.0.1:23001/mcp`。浏览器访问健康检查可查看 `ready` 状态。[健康检查](http://127.0.0.1:23001/health) · [HTTP 与 MCP 接口文档](../../docs/develop/zzz/backend/README.md)

| 命令 | 操作 |
| --- | --- |
| `tools/macos/onedragon enter` | 进入已登录的云游戏会话 |
| `tools/macos/onedragon run daily_signin` | 单独执行「每日抽签」，其他应用 ID 见 `apps` |
| `tools/macos/onedragon one-dragon` | 连跑当前实例启用的日常 |
| `tools/macos/onedragon status` | 查看窗口及服务最近一项任务的状态 |
| `tools/macos/onedragon cancel` | 停止服务正在执行的任务 |
| `tools/macos/onedragon stop` | 关闭本项目的后台服务 |

任务提交后异步执行。`status` 显示 `running` 时仍在运行，终态为 `success`、`failed` 或 `stopped`。服务日志可用 `tail -f .install/macos/server.log` 查看。桌面和服务各自管理自己的任务，同一账号请等当前任务结束后再切换入口。

## 7. 运行开发回归测试（可选）

测试用例在独立的 `zzz-od-test` 仓库。在项目根目录执行以下命令，使用与本版本配套的测试提交。已有测试仓时可跳过克隆，先在测试仓运行 `git fetch origin feat/macos-cloud-client`，再切换到下列提交。

```sh
tools/macos/setup.sh --dev
git clone --branch feat/macos-cloud-client https://github.com/alibaba-miji/zzz-od-test.git zzz-od-test
git -C zzz-od-test switch --detach ece1d1743c863343c7446595173fb1f49e664d5a
tools/macos/onedragon test -q
```

测试入口使用本项目的 Conda 环境，自动设置源码和 Qt 插件路径，采用离屏 Qt 并启用集成测试。命令结束时，pytest 会汇总通过、失败和跳过的数量。Finder 的系统授权和游戏内实机流程分别按第 4、5 步验证。

## 8. 升级与卸载

**修复本版本的安装**时，退出桌面窗口，运行 `tools/macos/onedragon stop`，在原项目根目录重跑 `tools/macos/setup.sh`，再启动和核对权限。若曾指定 `--app-dir`，重装时继续使用同一路径。

**更新当前分支**时，先退出桌面、停服务、备份 `config/` 和自定义资源。在项目根目录运行 `git pull --ff-only`，再重复第 3、4 步。

**移动源码目录**时，先备份自己的设置，记下原应用与缓存位置。在新目录重复第 2 至 4 步，创建该目录的 Conda 环境，再迁入自己的配置。若新旧项目并存，使用 `--app-dir` 为新项目选择独立的应用目录。

**卸载**时，先退出一条龙桌面窗口，运行以下命令，记下实体应用和本项目 Qt 缓存的完整路径。

```sh
tools/macos/onedragon stop
cat .install/macos/gui-path
dirname "$(readlink .install/macos/qt-plugins)"
```

1. 将上面显示的「绝区零一条龙.app」和本项目的 Qt 缓存子目录移到废纸篓。缓存形如 `~/Library/Caches/com.onedragon.zzz.macos/<20位项目标识>/`。Finder 中按 ⇧⌘G 可直接输入目录路径。
2. 将项目的 `.install/macos/` 移到废纸篓，即可删除该项目的 Conda 环境、包缓存、服务和启动日志，以及由脚本下载的项目专用 Miniforge。若只想卸载运行环境并保留现有设置，请保留源码目录和 `config/`。
3. 需要收回模型空间时，可在 `assets/models/` 中移除本次安装的四个目录，分别是 `onnx_ocr/ppocrv6`、`flash_classifier/yolov8n-640-flash-20250921`、`hollow_zero_event/yolov8s-736-hollow-zero-event-0126`、`lost_void_det/yolov26n-736-lost-void-det-20260630`。若要同时删除整个项目，先备份自己的配置和自定义资源，再将项目目录移到废纸篓。
4. 在「系统设置 → 隐私与安全性」按需移除一条龙的授权。国服「云·绝区零」及其登录状态由独立客户端管理。
