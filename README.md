# 雾港撤离

本仓库只收录源码、工程配置和必要的文本数据。克隆后可以检查网页端类型、测试游戏逻辑。完整运行游戏还需要另行恢复素材。

| 目录 | 内容 |
| --- | --- |
| [godot](godot/) | Godot 4.7.2 工程、GDScript、场景、着色器、地图布局和字幕 |
| [web-src](web-src/) | TypeScript 网页客户端、构建工具和测试 |
| [art](art/) | Blender 脚本、音效制作脚本和配音台词 |
| [dev](dev/) | 回归测试、导出、打包和预览工具 |

## 不依赖媒体的检查

在项目根目录使用 Node.js 24 和 npm 执行以下命令。请保留 `web-src` 与 `godot` 的相对位置，网页端会读取工程中的 JSON 和着色器。

```sh
cd web-src
npm ci
npm run check
node qa/difficulty.mjs
node qa/gameplay-checks.mjs
```

## 恢复本地资源

- **Godot**　从相同版本的完整工程补齐 `godot/assets/` 下的模型、纹理、字体、音频、二进制资源及对应的 `.import` 文件，以及 `godot/icon.svg`。用 Godot 导入 [project.godot](godot/project.godot)，等待导入完成后按 F5。
- **网页端**　补齐 `web/assets/` 后，在 `web-src/` 中运行 `npm run build`，静态站点输出到 `web/`。
- **Windows**　启动脚本和导出预设使用 `dev/tools/godot/` 下的编辑器和 `dev/tools/templates/` 下的导出模板。Windows 成品输出到 `windows/`。

完整工程中的本地素材、依赖、测试输出、历史版本和发行包由 [.gitignore](.gitignore) 排除。
