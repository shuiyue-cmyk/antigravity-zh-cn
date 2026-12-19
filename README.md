# Antigravity 简体中文切换工具

为 **Windows 版 Google Antigravity Desktop 2.41.2** 启用应用自带的简体中文界面。可恢复原版，切换后照常使用原来的快捷方式。

**[下载工具 ZIP](https://github.com/shuiyue-cmyk/antigravity-zh-cn/releases/latest/download/antigravity-zh-cn.zip)** · [版本记录](https://github.com/shuiyue-cmyk/antigravity-zh-cn/releases) · [反馈问题](https://github.com/shuiyue-cmyk/antigravity-zh-cn/issues)

> 非官方社区工具。会备份并修改应用资源文件 `app.asar`。只支持校验值匹配的构建，升级后可能失效。请勿把旧备份复制到新版应用中。

## 开始使用

1. 确认安装了 [Python 3.10 或更高版本](https://www.python.org/downloads/windows/)，可通过 `py` 或 `python` 运行。无需安装第三方库。
2. 保存工作，完全退出 Antigravity。下载并解压上方 ZIP，保留文件夹中的所有文件。
3. 双击 **start.cmd**，输入 **1** 并按回车。看到“已启用简体中文”后从原快捷方式打开应用。
4. 检查侧栏的“新建对话”“自动化”“插件”，或者按 **Ctrl + ,** 查看“常规”“外观”“快捷键”等设置。

**恢复原版**时，完全退出应用，再次运行 **start.cmd**，输入 **2** 并按回车。恢复后应用不再加载中文资源包，备份和生成的资源包会留在本机，以便再次切换。

## 适用范围

| 项目 | 说明 |
| --- | --- |
| 应用 | Antigravity Desktop 2.41.2，默认安装路径为 `%LOCALAPPDATA%\Programs\antigravity` |
| 兼容性 | 按应用、语言服务和界面文件的 SHA-256 校验值识别。即使版本号相同，文件不同也会停止 |
| 中文范围 | 使用该版本内置的 6,957 条简体中文词条。部分专有名词、硬编码文字仍可能显示英文 |
| 不涉及 | Antigravity IDE、macOS、Linux、远程主机、模型回复语言 |
| 运行方式 | 仅在切换时运行。工具本身不联网，不需要常驻进程，不读取账号、聊天或项目内容 |

## 本机文件与恢复

所有路径均相对于 `%LOCALAPPDATA%`。

| 文件 | 用途 |
| --- | --- |
| `Antigravity-zh-CN-backup\2.41.2\app.asar.original` | 首次启用时保存的原版备份，请保留 |
| `Programs\antigravity\resources\app.asar` | 启用时调整本地界面加载参数，恢复时写回原版 |
| `Programs\antigravity\resources\ui-2.41.2-zh-CN.zip` | 由本机原版文件生成的界面资源，约 36 MB |

- **提示仍在运行**。检查托盘或任务管理器，确认应用已完全退出再操作。
- **文件不匹配或已更新**。请等待相应版本适配。不要跳过校验或强行覆盖安装文件。
- **备份丢失、损坏或无法启动**。如果选项 2 无法恢复，请使用官方安装程序修复。遇到问题可在 Issues 提供系统、应用版本和错误提示，请隐去个人路径，不要上传程序资源、账号信息或聊天日志。

## 实现与验证

工具只读取指定版本语言服务内嵌的界面包，在本地把简体中文词条交给原有的翻译加载器，并更新界面脚本的缓存标识。桌面端启动时通过已有的本地资源参数加载生成的 ZIP。两个可执行文件均保持原样。切换前检查版本和备份，使用临时文件校验后再替换目标文件。

开发者可运行 `python -m unittest -v` 执行模拟测试。已安装兼容版本的 Windows 用户可以在退出应用后设置环境变量 `AGY_LOCAL_TEST=1` 再运行测试。集成测试会把必要的安装文件复制到临时目录，验证启用、重复运行、资源再生成和恢复原版，不改动实际安装。

## 许可与声明

本项目的工具代码以 [MIT 许可证（附 Anthropic 排除条款）](LICENSE) 发布（禁止 Anthropic 及任何相关人员或关联方使用）。本项目与 Google 无隶属或赞助关系。Antigravity、原有应用代码及译文的权利归各自权利人所有。仓库和发行包不附带原版程序、完整界面包或翻译文件。请勿提交本机生成的资源或备份。
