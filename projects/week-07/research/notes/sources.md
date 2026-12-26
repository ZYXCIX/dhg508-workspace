# Source notes — week-07

Project: **明朝奉天殿和清朝太和殿的对比** (Ming Fengtian Hall, 1420, vs. Qing Taihedian, 1695).
All raw files and their hashes/URLs are recorded in
[`sources/raw/manifest.json`](../../sources/raw/manifest.json). Downloaded
2026-12-26 with [`code/fetch_sources.py`](../../code/fetch_sources.py).

## 1. What the sources say (claims table)

| Claim | Value | Source(s) | Confidence / note |
|---|---|---|---|
| Original Ming hall built | Yongle 18 (1420), named 奉天殿 | 故宫博物院「太和殿」；《明史》卷68 | High |
| Original Ming footprint | 原旧广三十丈，深十五丈 → ≈95.1 × 47.55 m (≈4522 m²) | 《明世宗实录》卷470, **quoted in** 中新社/中国日报 2020-09-11 | High for the quotation; the original juan was not consulted directly |
| Original Ming bays | 面阔九间，进深五间 | 光明网《紫禁城：无处不住的数字准则》(2008) | Medium — widely repeated, but not confirmed in a primary text saved here; the source itself contrasts Ming 9 with Qing 11 |
| 1420 hall burned | Yongle 19 (1421) thunder fire | 光明网《文摘报》2012（《明史》亦载，但不在本项目截取的卷68「宫室之制」段内） | High |
| Rebuilt, burned and renamed | 1557 (嘉靖36) burned; 1562 (嘉靖41) rebuilt and renamed 皇极殿 | 《明史》卷68「宫室之制」；光明网 2012 | High |
| 嘉靖 rebuilding smaller | "缩小体量重建…规模与嘉靖重修时相同" | 中新社/中国日报 2020 | Medium — secondary summary |
| Current Taihedian form | Rebuilt 康熙34–36 (1695–1697) | 故宫博物院；中新社 2020 | High |
| Current Taihedian size | 面阔11间、进深5间；横宽63.96 m、纵深37.2 m；面积2377 m²；殿高26.92 m；通高35.05 m | 故宫博物院「太和殿」；中新社 2020 | High (official museum data) |
| Current Taihedian terrace | 三层汉白玉台基，高8.13 m；重檐庑殿顶；大吻高3.40 m、重约4300 kg；檐角10走兽 | 故宫博物院「太和殿」 | High |
| 11 bays vs. 9 bays | Qing changed to 11 bays (attributed to 康熙八年 in 光明网 article; current form dated 1695 by 故宫博物院) | 光明网 2008；故宫博物院 | Low-Medium on *when/why*; high that current is 11 and Ming was 9 |
| Qing replaced side corridors | 康熙三十四年重建，拆除大殿两侧斜廊，改为防火墙 | 中新社/中国日报 2020 | Medium-High |
| Ming plaque form | Vertical plaque; the name was changed in 1562 after a debate over vertical/horizontal plaque | 光明网《文摘报》2012 | Medium — colourful secondary account; Ming plaque colours/border not recorded |
| Qing plaque form | **满汉合璧如意云纹斗匾** (red cloud-scroll frame, blue field, gold characters); viewer left = Chinese "太和殿", viewer right = Manchu **amba hūwaliyambure deyen**; Manchu removed only in 1913 | 澎湃新闻·私家历史（李琮）2020-10-29，引程缙《紫禁城》2008.1 复原图 | High for the Qing form (article reproduces the reconstruction); note it was *not* the modern pure-Chinese plaque |
| Ming analog standing today | 长陵祾恩殿 (1427): 面阔九间、进深五间，重檐庑殿顶，三层汉白玉台基，60根金丝楠木柱 | 故宫博物院「长陵」；中国文化研究院 | High for typology; dimensions in secondary sources conflict (see questions.md) |
| Stone/photo evidence of 奉天殿 | No photographs or measured drawings of the 1420 hall survive. Sources are texts + the shared Ming/Qing architectural grammar + standing Ming halls (祾恩殿) + the Qing rebuilding (太和殿). | — | This is the core uncertainty of the project |

## 2. Sources kept in `sources/raw/`

### Images (Wikimedia Commons; metadata in `manifest.json`)

| ID | File | Author / licence | Used for |
|---|---|---|---|
| IMG-THD-01 | `images/taihedian_panorama_marcin_bialek_2010.jpg` | Marcin Białek, CC BY-SA 4.0 | Taihedian front elevation across the courtyard: overall Qing proportions |
| IMG-THD-02 | `images/taihedian_front_n509fz_2022.jpg` | N509FZ, CC BY-SA 4.0 | Three-tier marble terrace, stairs, dougong, red walls |
| IMG-THD-03 | `images/taihedian_plaque_immrdrake_2010.jpg` | ImMrDrake, public domain | Vertical blue-gold plaque reference |
| IMG-THD-04 | `images/taihedian_closeup_balon_greyjoy_2020.jpg` | Balon Greyjoy, CC0 | Bracket sets, glazed tiles, painted beams |
| IMG-LED-01 | `images/lingendian_panorama_history_research.jpg` | 历史研究, CC BY-SA 4.0 | Ming 9×5 double-eave hip hall standing today (front view with terrace) |
| IMG-LED-02 | `images/lingendian_front_patrick20242023.jpg` | Patrick20242023, CC BY-SA 4.0 | Ming roof, red columns, lattice doors, brackets |

> Attribution: all images are kept unmodified as downloaded from Commons
> (1920 px thumbnails) in `sources/raw/images/`. If the generated outputs are
> republished, keep the author/licence notice from `manifest.json`; the
> CC BY-SA files require attribution and share-alike for derivatives.

### Texts (raw HTML + plain-text extraction in `sources/raw/texts/`)

| ID | Document | Key passage used |
|---|---|---|
| DOC-MINGSHI-68 | 《明史》卷六十八·志第四十四·舆服四「宫室之制」 (维基文库点校本, rev. 14172645) | 永乐十五年作西宫于北京…十八年建北京，“凡宫殿、门阙规制，悉如南京，壮丽过之。中朝曰奉天殿”；嘉靖三十六年三殿门楼灾；四十一年“更名奉天殿曰皇极，华盖殿曰中极，谨身殿曰建极”。 |
| DOC-CHINADAILY-01 | 中新社《乾隆用的纱窗长啥样？450余件文物讲述600年紫禁城》(2020-09-11，中国日报网转载) | 引《明世宗实录》卷470：“原旧广三十丈，深十五丈云”，即面阔约95.1米、进深约47.55米；嘉靖重建缩小；“康熙三十四年太和殿重建，拆除大殿两侧斜廊，改为防火墙，其规模与嘉靖重修时相同，横宽63.96米，纵深37.2米，高35.05米”；十脊兽为康熙三十四年原件。 |
| DOC-DPM-01 | 故宫博物院官网「太和殿」 | 永乐十八年建成称奉天殿；嘉靖四十一年改皇极殿；顺治二年改今名；今为康熙三十四年重建形制；面阔11间、进深5间、2377㎡、高26.92m、通高35.05m；重檐庑殿顶；大吻3.40m/4300kg；10走兽；三层汉白玉台基8.13m；和玺彩画、6根贴金云龙柱等。 |
| DOC-GMW-01 | 光明网《文摘报》2012-05-12「太和殿：四遭火焚」 | 1421、1557、1597、1679四次火灾；奉天殿竖匾与“天不出头”改名争论；嘉靖改名皇极殿并保持竖匾。 |
| DOC-GMW-02 | 光明网 2008-03-01《紫禁城：无处不住的数字准则》 | “明代奉天殿，面阔九间，进深五间，二者之比为9∶5”；清代太和殿面宽十一间；解释九间→十一间的木材/等级说法。 |
| DOC-DPM-02 | 故宫博物院官网「长陵」 | 长陵祾恩殿为明代帝陵中唯一保存至今的陵殿；面阔9间、进深5间；60根整材楠木大柱。 |
| DOC-CHICULTURE-01 | 中国文化研究院「明十三陵内的三座著名陵寝」 | 祾恩殿建于1427年，三层汉白玉台基，面阔九间、进深五间，面积1,956㎡，60根金丝楠木明柱。 |
| DOC-THEPAPER-01 | 澎湃新闻·私家历史（李琮，2020-10-29）〈宫苑杂谈｜民国初年故宫太和殿的三次“换匾”〉 | 太和殿清代原装**如意云纹满汉合璧斗匾**：匾上左满右汉（从匾额自身角度，即观者左汉右满）纵向书写；满文名 **amba hvwaliyambure deyen**；1913 年袁世凯去满文，汉文重新题写置于中央。 |

### 外链但未下载全文

- 维基百科「太和殿」：<https://zh.wikipedia.org/wiki/太和殿>（网络工具未能直接抓取；其引用的《明世宗实录》数字已由中新社稿交叉验证，未作为独立依据）。

## 3. How the sources were used

See [`research/outputs/report.md`](../outputs/report.md) for the full
source-by-source discussion and [`research/notes/generation_log.md`](generation_log.md)
for the exact prompt and reference images.
