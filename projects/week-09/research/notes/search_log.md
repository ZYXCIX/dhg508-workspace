# 学术检索日志（Week 9 · 2026-12-27）

> 按课程要求，本次使用 `scholarly-search` 技能与 OpenAlex API（以及 Crossref、权威书目页）检索；未使用 OpenCode 的简单网页搜索。以下记录实际查询词、结果与取舍。

## 1. 实际使用的 OpenAlex 查询

| 查询词 | 用途 | 代表性结果 | 处理 |
|---|---|---|---|
| `Confucius Laozi meeting` | 找孔老会面的直接研究 | Galambos 2016, *Confucius and Laozi at the altar* | 留作延伸线索（仅摘要） |
| `Confucius Laozi legend` / `Confucius visit to Laozi historicity` | 找“传说层累”研究 | Galambos 2016；Goldin 2005 | 未直接回答“问礼”文献层累 |
| `孔子 老子 问礼` | 中文直接研究 | 时尚 2025《先秦两汉“孔子问礼于老子”文献用例》；陈东 2016；王伟凯 2016 | **选用时尚 2025**（OA 全文）；其余仅摘要/付费墙 |
| `Confucius Laozi Han dynasty` | 找汉代接受史 | van Els 2018（论语汉简）；诸子学 | 未直接相关 |
| `孔子见老子 汉画像石` | 图像史料 | 李强 2009；郑立君、赵莎莎 2013；陈东 2016 | 作为背景线索，不纳入三项文献 |
| `digital games as history historical representation` | 找历史游戏理论 | Kapell & Elliott 2013；Spanos 2021；Fogu 2009 | 转入 Chapman |
| `Digital Games as History Chapman` | 定位 Chapman 专著与书评 | 书评 Rollinger 2019（OA）；Bazile 2017；Pfister 2018；Kondyli 2020 | **选用 Chapman 2016**，以 Rollinger 书评核对 |
| `Adam Chapman historical game studies` | 找同作者 OA 文本 | Chapman & Foka 2016 导论；Chapman 2013  PhD thesis 记录 | 论文下载遇 Cloudflare，未绕过 |
| `procedural rhetoric persuasive games` | 找程序修辞 | Bogost 2007；Jacobs et al. 2020；Evans 2011 | **选用 Bogost 2007** |
| `procedural rhetoric Bogost definition` | 核对定义与页码 | 多篇 OA 论文引用 | 用 *Governmentality and Freedom in Pay Day and 14 Days* 核对 p. 28、p. 43 |
| `historical simulation game historical empathy` | 备选第三项 | Rantala 2011；Baldove et al. 2025 | 未选：与规则/机制关系不如 Bogost 直接 |

## 2. 权威书目与全文获取

- **时尚 2025**：OpenAlex 记录 `10.70693/rwsk.v1i3.786`，OA PDF 直接从期刊下载并通读（5 页）。
- **Chapman 2016**：Crossref 核对 DOI `10.4324/9781315732060`；原书与 Google Books 预览未能取得正文（Taylor & Francis 付费墙；Hull 仓储的博士论文下载触发 Cloudflare 验证，未绕过）。改用开放获取的 Rollinger 2019 详细书评（11 页 PDF）核对全书结构、论点与页码；另读 Chapman 2013 摘要。
- **Bogost 2007**：MIT Press 页面 403；作者官网书目页给出目录与官方定义；用两篇 OA 论文（ERIC EJ1107076；*Governmentality and Freedom in Pay Day and 14 Days*）核对“practice of using processes persuasively”为 p. 28、“possibility space”为 p. 43。Internet Archive 全文需借阅，未绕过。
- **原始文本**：维基文库 `action=raw` 获取，保存到 `sources/raw/texts/`；Week 8 的 16 篇只读复制。

## 3. 检索结论

1. 关于“孔子问礼于老子”的讨论，中文研究多集中在**文献层累、汉代政治化与汉画像石**。时尚 2025 直接处理后二者中的“师事序列”，且是 OA 全文，因此选为历史/文化意义的核心文献。
2. 英文历史游戏研究里，Chapman 提供了最贴合本项目的概念工具（developer-historian / player-historian、概念模拟 vs 现实主义模拟、三类 affordances）；虽原书付费，但通过详细书评可核对到具体页码。
3. 程序修辞（Bogost）能解释“规则如何承载论点”，恰好覆盖 Week 8 的程序规则、时代拦截与 Week 9 的弈棋机制；比“historical empathy”更贴近机制分析。
4. 三项文献形成互补：**文化记忆如何被层累（时尚）→ 游戏如何再现历史（Chapman）→ 规则如何表达论证（Bogost）**。
