# RSI · Rancho System I

RanchoSystem 的统一面板。所有系统和事项在一个页面里看：谁健康、谁卡住、卡在谁、下一步、截止倒计时、待你拍板的事。

## 用法

```
pip install pywebview               # 一次即可，桌面窗口需要它
python rsi.py                       # 打开桌面窗口，每分钟自动刷新
python rsi.py --browser             # 改用浏览器打开
python rsi.py --export 面板.html     # 导出离线快照
```

打包成桌面程序（Windows，在 PowerShell 里逐行运行）：

```
pip install pywebview pyinstaller
pyinstaller --onefile --windowed --name RSI --icon icons\RSI.ico --add-data "web;web" --add-data "config.json;." rsi.py
```

生成的 `dist\RSI.exe` 双击即开，没有命令行窗口。只监听本机地址。

## 数据从哪来

不另造数据。面板只读总控目录里已有的东西：

- `_总控\协议\事项登记.json`：有哪些系统和事项
- 每个事项目录下的 `总控状态.json`：遵守状态协议 v1
- `_总控\待决策.md`、`_总控\收件箱\*.md`：未勾选的条目

数据根目录默认是 `D:\Work`，可以用环境变量 `RSI_ROOT` 或本地文件 `config.local.json` 改。`config.json` 里的 `systems` 决定哪些事项算"系统"。

## 接入一个系统的面板

在它的 `总控状态.json` 的 `链接` 里加一项 `"面板": "<地址>"`，卡片上就会出现"打开面板"。

## 隐私

仓库里只有代码。所有个人数据只在本机读取，不进仓库，不上传。
