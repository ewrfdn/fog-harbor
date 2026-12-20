# 雾港撤离

**[在线试玩](https://hako.japaneast.cloudapp.azure.com/fog-harbor/)** · [WebGL 2 兼容模式](https://hako.japaneast.cloudapp.azure.com/fog-harbor/?renderer=gl) · 支持键鼠和触屏

你有 **18 分钟**穿过六个街区，集齐发电机零件，赶到六码头。启动升降机，登上楼顶，再守住停机坪 **6 分钟**，等最后一班直升机来接你。

[![雾港撤离主菜单，点击进入网页版](docs/screenshots/title.jpg)](https://hako.japaneast.cloudapp.azure.com/fog-harbor/)

## 游戏截图

| 战术地图 · 规划路线 | 河岸夜市 · 迎战断链者 |
| :---: | :---: |
| [![战术地图标出六个街区的零件和前往六码头的路线](docs/screenshots/map.jpg)](docs/screenshots/map.jpg) | [![在河岸夜市用转管机枪迎战断链者和尸群](docs/screenshots/night-market.jpg)](docs/screenshots/night-market.jpg) |
| **楼顶防守 · 最后一波** | **直升机撤离 · 飞离雾港** |
| [![在楼顶停机坪抵挡第六波感染者](docs/screenshots/rooftop.jpg)](docs/screenshots/rooftop.jpg) | [![救援直升机飞离六码头，身后爆炸照亮港湾](docs/screenshots/extraction.jpg)](docs/screenshots/extraction.jpg) |

## 源码目录

仓库包含源码、工程配置、必要的文本数据和上面的截图。克隆后可以检查网页端类型、测试游戏逻辑。完整运行游戏还需要另行恢复素材。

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
