# Week 9 投影片 · 孔子适周问礼：五幕行旅

10 分钟展示（9.5 分钟正文 + 2 张 0 分钟备份页），使用 **DAIHUM Reslides**（Exhibit 主题，React 19 + Vite + Markdown）。含一个可现场操作的嵌入网页原型。

## 文件

```text
slides/
├── slides.md                     投影片源文件（14 页；每页含中文讲稿备注与 minutes）
├── styles/index.css              版式：场景四问 2×2、证据标签、嵌入原型、账本表、学者三栏、技术层
├── public/
│   ├── demo/five-scenes.html     离线互动原型（单文件，无外部依赖）
│   └── images/                   原型五幕截图（demo-01…05）与 Week 8 实机截图（week8_*）
├── scripts/
│   ├── reslides.mjs              跨平台包装：调用本地 reslides-main 的 CLI
│   ├── serve.mjs                 静态服务 dist（预览用）
│   └── shoot.mjs                 Playwright 逐页截图 + 溢出/控制台检查
├── package.json
└── vite.config.ts
```

## 运行

前置：Node.js ≥ 18；本地有 `reslides-main`（默认在 `../../../../reslides-main`，即 `学期1/reslides-main`）。若路径不同，设置环境变量 `RESLIDES_DIR`。

```powershell
cd projects/week-09/slides

# 1) 本地演示（幻灯片 http://localhost:3100/ ；讲者模式 http://localhost:3100/#/presenter/ ）
npm run dev

# 2) 构建静态站点到 dist/
npm run build

# 3) 本地预览 dist/（http://127.0.0.1:3101/）
npm run preview

# 4) 自动走查 + 逐页截图（输出到 ../research/outputs/slides/）
npm run shots

# 5) 重新生成五幕原型截图并验证原型（输出到 public/images/ 与 ../research/outputs/screenshots/）
npm run demo
```

> 不使用 npm 也可以直接：`node scripts/reslides.mjs slides.md --port 3100`（开发）或 `node scripts/reslides.mjs build slides.md --out dist`（构建）。

## 页面结构（约 9.5 分钟；第 13–14 页为备份，0 分钟）

1. 封面 · 五幕问礼（0.4′）
2. 设计总览 · 五幕场景（0.7′）
3. 现场演示 · 嵌入五幕原型（0.8′）
4. 第一幕 鲁城门 · 装车与辞行（1.0′）— 时尚 2025
5. 第二幕 宋郑之野 · 观风与问道（1.0′）— Chapman 2016
6. 第三幕 周守藏室 · 以简问礼（1.0′）— 时尚 2025
7. 第四幕 庭院弈棋 · 礼弈（1.0′）— Bogost 2007
8. 第五幕 洛邑河边 · 临水赠言（1.0′）— Chapman 2016
9. 证据账本 · 据／推／设逐幕对照（0.55′）
10. 学术对话 · 三件文献（0.75′）
11. 技术架构（1/2）· 五层分工（0.7′）
12. 技术架构（2/2）· 能力与限制（0.6′）
13. 参考与延伸（备份）
14. Week 8 实机画廊（备份）

每页的讲稿备注在该页末尾的 `<!-- ... -->` 中，在 Presenter Mode（`/#/presenter/`）可见并可配合倒计时排练。完整大纲见 `../research/notes/outline.md`。

## 嵌入原型说明

`public/demo/five-scenes.html` 是单文件原生 HTML/CSS/SVG/JS 原型：五幕共用一份“行旅账本”，最少完成度 15 条（据 5 · 推 6 · 设 4）。无需网络或 API；可直接双击打开，也可被投影片第 3 页的 `<iframe>` 嵌入。它在投影片中设 `fit: false`（避免 theme 的缩放影响 iframe 内部尺寸），故第 3 页用固定高度 688px 的自定义版式。

## 样式备注

- 主题自带 `Newsreader` / `DM Sans`；中文使用系统字体回退（`Songti SC`/`SimSun`/`Microsoft YaHei`）。
- 展示标题在 Exhibit 主题中强制单行（过长会省略号），本 deck 的标题均控制在约 22 个汉字以内。
