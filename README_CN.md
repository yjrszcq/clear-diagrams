# 图序 · Clear Diagrams

[English](README.md) | 简体中文

把需求、论文、代码或已有图整理成流程图和时序图。Agent 规划内容，Python 脚本负责排版、标注、连线，导出 SVG、PNG、可编辑的 JSON 和可复用的 Python 源码。

## 安装

需要 Bash 和 Python 3.9+，远程安装还需要 `curl`。PNG 的额外依赖见[绘图与导出](docs/guides/guide_CN.md#绘图与导出)。

**交互式安装** · 在菜单中选择一个或多个 Agent，再选择用户级或项目级安装。

```bash
curl -fsSL https://raw.githubusercontent.com/yjrszcq/clear-diagrams/main/install.sh | bash
```

**参数式安装** · 以下命令为当前用户的 Codex 安装图序。

```bash
curl -fsSL https://raw.githubusercontent.com/yjrszcq/clear-diagrams/main/install.sh | bash -s -- --harness codex --scope user
```

已有本地仓库时，在仓库根目录运行 `bash install.sh` 打开菜单，或运行 `bash install.sh --harness codex --scope user` 直接安装。其他目标和路径见[安装指南](docs/guides/guide_CN.md#安装)。

**让 Agent 安装** · 将以下请求发给 Agent。默认目录为 `~/.agents/skills/clear-diagrams/`。

```text
请按照仓库里的 INSTALL.md 为我安装图序。仓库地址是 https://github.com/yjrszcq/clear-diagrams
```

## 使用

重新加载技能或重启 Agent 后，可以在 Codex 中这样提问。

```text
用 $clear-diagrams 画出报表导出流程。区分用户拿到任务编号、文件可供下载的时刻，
并标明导出失败时会发生什么。
```

[使用指南与示例](docs/guides/guide_CN.md) · [Agent 安装说明（英文）](INSTALL.md) · [技能指令](SKILL.md) · [MIT 许可证](LICENSE)
