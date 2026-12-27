---
framework: react
theme: exhibit
title: "孔子适周问礼：五幕行旅"
routerMode: hash
layout: cover
kicker: DHG508 · Week 9 · 设计展示
meta: DAIHUM Reslides
duration: 10min
timer: countdown
minutes: 0.4
---

# 适周问礼

——孔子与老子的对话

::by::

张扬 · 岭南大学

<!--
000–024（0.4 分钟）

各位好。我展示的是 Week 8「孔子适周问礼」的 Week 9 扩展：五幕行旅——鲁城门、宋郑之野、周守藏室、庭院弈棋、洛邑河边。它不只是一个故事，而是一个带证据分级、可玩、可查证的历史模拟设计。
-->

---
kicker: 01 · 设计总览
minutes: 0.7
---

# 五幕场景

<div class="body col">
  <div class="route">
    <div class="step"><span class="yr">01</span><p class="what">鲁城门</p><p class="how">装车与辞行</p></div>
    <div class="arrow">→</div>
    <div class="step"><span class="yr">02</span><p class="what">宋郑之野</p><p class="how">观风与问道</p></div>
    <div class="arrow">→</div>
    <div class="step"><span class="yr">03</span><p class="what">周守藏室</p><p class="how">以简问礼</p></div>
    <div class="arrow">→</div>
    <div class="step"><span class="yr">04</span><p class="what">庭院弈棋</p><p class="how">礼弈</p></div>
    <div class="arrow">→</div>
    <div class="step"><span class="yr">05</span><p class="what">洛邑河边</p><p class="how">临水赠言</p></div>
  </div>
  <div class="grid3">
    <div class="frame hot"><span class="label">你 = 南宫敬叔</span><div class="text">
      <p>鲁国大夫，随行问礼，也是这次旅程的<b>车马赞助人</b>。</p>
      <p>第一人称走入：可看、可问、可试，也可沉默。</p>
    </div></div>
    <div class="frame"><span class="label">三条规则：让模拟不胡来</span><div class="text">
      <p><b>能做什么，程序说了算。</b>AI 只提议行动；能不能走到、听见、回答，由<b>程序</b>按规则检查。</p>
      <p><b>只知道眼前的事。</b>孔子、老聃只感知同处一室的人、物与刚说过的话，隔墙听不见。</p>
      <p><b>不说后代的话。</b>系统拦截后世书名与词汇，前 518 年的人不会“剧透”未来。</p>
    </div></div>
    <div class="frame"><span class="label">行旅账本与三位学者</span><div class="text">
      <p><b>行旅账本：</b>记录每次行动的出处。</p>
      <p><b>学术对话：</b><b>时尚 2025</b> · <b>Chapman 2016</b> · <b>Bogost 2007</b>。</p>
    </div></div>
  </div>
</div>

::foot::

基础：Week 8「孔子适周问礼」3D 自主 Agent 模拟（洛邑院落 5 节点 · 21 项要素 · 28 段史料）；Week 9 扩展为五幕行程与可玩原型。

<!--
024–066（0.7 分钟）

先给全图：五幕从鲁国城门出发，穿过宋、郑之野，到洛邑的守藏室、庭院与河边。你不是孔子——你是南宫敬叔，鲁国大夫，也是这次问学的车马赞助人。三条规则撑起这个模拟：程序规则、局部感知、时代错置拦截；一份行旅账本记录每次行动的出处；三位学者分别对应文化记忆、历史游戏与程序修辞。下面先看现场可玩的原型，再逐幕拆解。
-->

---
kicker: 02 · 现场演示
minutes: 0.8
fit: false
---

# 五幕不是分镜，是五种可操作的看历史的方法。

<div class="body">
<div class="demolayout">
  <div class="demoframe">
    <span class="label red">可玩原型 · 五幕行旅（离线单页，可直接点击）</span>
    <iframe src="/demo/five-scenes.html" title="孔子适周问礼·五幕行旅 互动原型" loading="eager" />
    <div class="cap">地址：<code>slides/public/demo/five-scenes.html</code> · 原生 HTML/CSS/SVG/JS · 无外部依赖 · 无 API 调用</div>
  </div>
  <div class="demo-side">
    <div class="dstep"><span class="n">01 · 装车</span><h4>鲁城门</h4><p>三件有据之物缺一不可；“行囊”里每件东西都能点开看出处或虚构理由。</p></div>
    <div class="dstep"><span class="n">02 · 观风</span><h4>宋郑之野</h4><p>一日三停，线索入账；走完三处，可完全核实者仍是 0 条。</p></div>
    <div class="dstep"><span class="n">03 · 问礼</span><h4>周守藏室</h4><p>四枚竹简，四则礼案；每个回答都带原文出处，老聃也可以默然。</p></div>
    <div class="dstep"><span class="n">04 · 礼弈</span><h4>庭院弈棋</h4><p>17 道棋盘，你执黑对老聃；“争”与“不争”都记进棋谱与账本。</p></div>
    <div class="dstep"><span class="n">05 · 赠言</span><h4>洛邑河边</h4><p>三句送行只带走一句；涟漪之后，展开五幕账本。</p></div>
  </div>
</div>
</div>

::foot::

演示走完一遍：账本 15 条（据 5 · 推 6 · 设 4）；若四则礼案全问，据增至 8（共 18 条）。Playwright 自动走查：控制台 0 报错。

<!--
066–114（0.8 分钟）· 现场演示

我先在嵌入的原型里快速走一遍五幕。请跟我看操作：
1）鲁城门：点“一乘车、两马、一竖子”，再点“揖别启程”。
2）宋郑之野：依次点宋之社树、郑之乡校、野渡残简——注意最后一张标着“后世回响”，因为“礼失而求诸野”是东汉人说的。
3）周守藏室：取“助葬遇日食”这枚竹简，看老聃的回答与出处；他还有“默然”。
4）庭院弈棋：在 17 道棋盘上下两手，点“收官”。
5）洛邑河边：选一句赠言，河面起涟漪，账本变成 15 条：据 5、推 6、设 4。
每种操作其实对应一种看历史的方法：清单核查、田野观察、档案提问、规则实践、取舍与回望。下面逐幕说设计、历史、学者和贡献。
-->

---
kicker: 03 · 第一幕 · 鲁城门
minutes: 1.0
---

# 鲁城门：先有车马与同行者，才有“适周问礼”。

<div class="body">
<div class="scene">
  <div class="left">
    <div class="shot">
      <img src="/images/demo-01-gate.png" alt="第一幕鲁城门：装车与辞行原型截图，显示一乘车、两马、一竖子已备，出现《史记·孔子世家》引文" />
      <div class="cap"><b>可玩原型 · 第一幕 装车与辞行</b><span>自建原型截图</span></div>
    </div>
    <div class="tagrow"><span class="tag e"><b>据</b>车马 · 竖子</span><span class="tag i"><b>推</b>鲁城门 · 驻车场</span><span class="tag x"><b>设</b>行囊清单</span></div>
    <p class="snote"><b>怎么玩：</b>点击物件装入行囊，每件弹出出处；“一乘车、两马、一竖子”三件必选，集齐后“揖别启程”。</p>
  </div>
  <div class="four">
    <div class="blk red"><div class="lab"><span>设计 · 玩什么</span><i>01</i></div><p>你以南宫敬叔身份清点行装：三件有据之物缺一不可，礼简、束脩、蓑衣可选。点每件物品，立刻看见它的史料依据或虚构理由。</p></div>
    <div class="blk"><div class="lab"><span>历史 · 文化意义</span><i>02</i></div><p>《史记·孔子世家》：“鲁君与之一乘车，两马，一竖子俱，适周问礼。”车马不是布景，是鲁国大夫赞助问学的<b>物质条件</b>；出发本身就是一次礼。</p></div>
    <div class="blk"><div class="lab"><span>学者 · 时尚 2025</span><i>03</i></div><p class="q">汉代文献把“孔子问礼”凝练为“孔子师老聃”，编入“帝王师”序列，背后是经学与政治理想（pp. 198–201）。</p></div>
    <div class="blk"><div class="lab"><span>贡献 · 回应与延伸</span><i>04</i></div><p>把“师事”还原为有赞助人、有车马、有随从的旅程：玩家（大夫）不是后世序列的注脚，而是供养者——<em>谁供养了“帝王师”？</em></p></div>
  </div>
</div>
</div>

::foot::

史料：《史记·孔子世家》；《孔子家语·卷三·观周》。图：自建原型截图。动画与界面属设计（设）。

<!--
114–174（1.0 分钟）

第一幕，鲁城门。设计上，它不是“挥手告别”，而是“装车”：一乘车、两马、一竖子三件必选，礼简、束脩、蓑衣可选；每点一件东西，就弹出它的证据等级与出处。
历史上，《史记·孔子世家》只给了我们一句很硬的事实：南宫敬叔请于鲁君，“鲁君与之一乘车，两马，一竖子俱，适周问礼”。车马不是布景——它说明这次问学是由鲁国大夫赞助的；出发本身就是一次礼。
时尚 2025 的论文告诉我们，到汉代，这个故事被凝练成“孔子师老聃”，并编进“帝王师”的序列，为经学家的政治理想服务。我们的设计就回应这一点：把“师事”还原成有赞助人、有车马、有随从的旅程。玩家是那个赞助的大夫，所以会自然追问：谁供养了“帝王师”？——这就是第一幕的贡献。
-->

---
kicker: 04 · 第二幕 · 宋郑之野
minutes: 1.0
---

# 宋郑之野：田野只给线索，不给“足征”的结论。

<div class="body">
<div class="scene">
  <div class="left">
    <div class="shot">
      <img src="/images/demo-02-wilds.png" alt="第二幕宋郑之野：观风图上有宋之社树、郑之乡校、野渡残简三处停靠，三处均已记录，显示《汉书·艺文志》引文并标注为后世回响" />
      <div class="cap"><b>可玩原型 · 第二幕 观风与问道</b><span>自建原型截图</span></div>
    </div>
    <div class="tagrow"><span class="tag i"><b>推</b>三处风土见闻</span><span class="tag x"><b>设</b>路线 · 地形 · 三停</span><span class="tag e"><b>据</b>引文出处</span></div>
    <p class="snote"><b>怎么玩：</b>一日只能停三处；点击“停而观之”，见闻入账，但账本写明“线索 3 条，可完全核实者 0 条”。</p>
  </div>
  <div class="four">
    <div class="blk red"><div class="lab"><span>设计 · 玩什么</span><i>01</i></div><p>一张“观风图”穿越宋（殷后旧土）与郑：宋之野社树、郑之野乡校、野渡残简。最后一张“残简”标为<b>后世回响</b>，示范时代错置拦截。</p></div>
    <div class="blk"><div class="lab"><span>历史 · 文化意义</span><i>02</i></div><p>孔子论礼最重“征”：“殷礼，吾能言之，宋不足征也；文献不足故也。”（《论语·八佾》3.9）“天子失官，学在四夷”（《左传·昭公十七年》，前 525）。野地保存记忆，也暴露文献之不足。</p></div>
    <div class="blk"><div class="lab"><span>学者 · Chapman 2016</span><i>03</i></div><p class="q">游戏是 developer-historian 与 player-historian 共同“historying”的场所（pp. 15, 22, 51）；他区分“现实主义模拟”与“概念模拟”（pp. 82–83）。</p></div>
    <div class="blk"><div class="lab"><span>贡献 · 回应与延伸</span><i>04</i></div><p>这段路无文献可征，所以用“概念模拟”（地图＋账本）而非写实风景：地图本身就是认识论声明。账本让玩家审计开发者的选择——“行者之眼”与“史家之眼”同屏。</p></div>
  </div>
</div>
</div>

::foot::

史料：《论语·八佾》3.9；《左传·昭公十七年》。注：《汉书·艺文志》“礼失而求诸野”为东汉文本，仅作后世回响，不入前 518 年角色之口。

<!--
174–234（1.0 分钟）

第二幕，宋郑之野。从鲁到洛邑要穿过宋和郑。设计是一张“观风图”：一天只够停三处——宋之野的社树、郑之野的乡校、野渡的残简。每停一处，见闻进入账本，但三处走完，账本会告诉你：线索三条，可完全核实者零条。
为什么？因为孔子自己就说：“殷礼，吾能言之，宋不足征也；文献不足故也。”宋是殷商后裔的旧土，但连孔子都说证据不够。另一句“天子失官，学在四夷”出自《左传》昭公十七年，比这次适周还早七年——学问散到了四方。
这里要特别说明：我们很想用“礼失而求诸野”做主题句，但一查，它出自东汉《汉书·艺文志》，晚了六百年。所以我们把它做成一张“后世回响”卡，标为“设”，不让前 518 年的人说这句话——这正好演示了时代错置拦截。
Chapman 帮我们为这个选择辩护：游戏不是只有写实一种。他说有“现实主义模拟”和“概念模拟”，前者想让你看见过去的样子，后者用地图、规则告诉你过去如何运作。宋郑之野没有文献可征，所以我们老实用概念模拟。这也是我们的延伸：让玩家同时看见“行者之眼”和“史家之眼”，去审计开发者-历史学家的选择。
-->

---
kicker: 05 · 第三幕 · 周守藏室
minutes: 1.0
---

# 周守藏室：问礼不是“听训”，是四则具体礼案。

<div class="body">
<div class="scene">
  <div class="left">
    <div class="shot">
      <img src="/images/demo-03-archive.png" alt="第三幕周守藏室：老聃在竹简架与漆案之间，面板显示四枚竹简礼案，其中助葬遇日食已请问并给出《礼记·曾子问》原文" />
      <div class="cap"><b>可玩原型 · 第三幕 以简问礼</b><span>自建原型截图</span></div>
    </div>
    <div class="tagrow"><span class="tag e"><b>据</b>守藏室 · 四则问礼</span><span class="tag i"><b>推</b>竹简架 · 漆案</span><span class="tag x"><b>设</b>Agent 规则 · 默然权</span></div>
    <p class="snote"><b>怎么玩：</b>四枚竹简＝四则礼案：助葬遇日食 / 迁主必跸 / 史佚下殇用棺 / 伯禽金革变礼；答必有原文出处；老聃也可以“默然”。</p>
  </div>
  <div class="four">
    <div class="blk red"><div class="lab"><span>设计 · 玩什么</span><i>01</i></div><p>Week 8 已建成的 3D 守藏室在此保留：第一人称入堂问礼。原型把四则礼案做成可点击交互，接上 SQLite 史料库（28 段，27 段前 518 年可检索）。</p></div>
    <div class="blk"><div class="lab"><span>历史 · 文化意义</span><i>02</i></div><p>《史记》：“周守藏室之史也。”《礼记·曾子问》存孔子四引“吾闻诸老聃”：日食止柩、止哭听变；迁主必跸；下殇用棺；伯禽金革变礼。问礼的核心是<b>旧典如何用于例外</b>。</p></div>
    <div class="blk"><div class="lab"><span>学者 · 时尚 2025</span><i>03</i></div><p class="q">孔子所师甚众，唯独“师老子”影响最深：所问集中于礼与道，接近孔子思想的核心（p. 201）。</p></div>
    <div class="blk"><div class="lab"><span>贡献 · 回应与延伸</span><i>04</i></div><p>把“师事”拆成四个可问、可查、可拒答的礼案：孔子带着具体案件核对旧典，不是被动受教；老聃的权威首先是<b>档案馆的制度权威</b>，而非后世道家教主。</p></div>
  </div>
</div>
</div>

::foot::

史料：《史记·老子韩非列传》；《礼记·曾子问》。Week 8 已实现 3D 守藏室、双自主 Agent 与 SQLite 证据库（3D 实机见 `research/outputs/screenshots/`）。

<!--
234–294（1.0 分钟）

第三幕，周守藏室。这是五幕里证据最硬的一幕，也是 Week 8 已经建好的 3D 场景：第一人称走进守藏室，老聃在竹简架和漆案后面。
设计上，我们把“问礼”具体化成四枚竹简，来自《礼记·曾子问》里孔子四次说“吾闻诸老聃”的礼案：助葬路上遇到日食，停柩、止哭、等天亮；天子国君去世，群庙神主迁藏祖庙，出入必跸；史佚的儿子下殇用棺；伯禽在丧期遇到金革之事。每个回答，原型直接给出原文和出处；旁边还有“请老聃默然”——沉默权也是角色判断，不是每问必答。
文化意义上，这告诉我们“问礼”不是听一番大道理，而是带着具体案件核对旧典：旧典如何用于例外。老聃的权威，首先是档案馆的制度权威。
时尚 2025 也提醒我们：在孔子所师的众人里，只有“师老子”影响最深，因为问的是礼与道，接近孔子思想核心。我们的贡献是把这个“师事”拆开：孔子不是被动受教，而是主动提问、带案核对；这比“帝王师”的序列更接近《曾子问》里的真实关系。
-->

---
kicker: 06 · 第四幕 · 庭院弈棋
minutes: 1.0
---

# 庭院弈棋：把“争与不争”写进 17 道的规则里。

<div class="body">
<div class="scene">
  <div class="left">
    <div class="shot">
      <img src="/images/demo-04-go.png" alt="第四幕庭院弈棋：十七道棋盘上黑白棋子分布，老聃执白，面板显示手数、提子数与棋谱，并标注盘制与材质属推、简化规则属设" />
      <div class="cap"><b>可玩原型 · 第四幕 礼弈</b><span>自建原型截图</span></div>
    </div>
    <div class="tagrow"><span class="tag e"><b>据</b>弈之存在（《左传》《论语》）</span><span class="tag i"><b>推</b>17 道盘制 · 材质 · 棋风</span><span class="tag x"><b>设</b>简化规则 · 交互</span></div>
    <p class="snote"><b>怎么玩：</b>你执黑先行，点交叉点落子；连子无气即被提，禁自杀、简单劫；可随时“收官”。<b>棋盘取汉魏通行的 17 道制式</b>（望都东汉石盘；邯郸淳《艺经》）；春秋无棋盘实物，盘制属推。规则为十分钟演示作简化；老聃（白）偏好有气、少提子、少接触——“不争”是评分函数，不是台词。</p>
  </div>
  <div class="four">
    <div class="blk red"><div class="lab"><span>设计 · 玩什么</span><i>01</i></div><p>17 道棋盘取汉魏通行制式（望都东汉石盘、邯郸淳《艺经》）；春秋无棋盘实物，盘制属推。为十分钟演示，规则作简化：落子、提子、禁自杀、简单劫，随时可收官；孔老点评、棋谱与账本一并记录。</p></div>
    <div class="blk"><div class="lab"><span>历史 · 文化意义</span><i>02</i></div><p>春秋只证“弈”存在：《左传·襄公二十五年》（前 548）“弈者举棋不定，不胜其耦”；《论语·阳货》17.22“不有博弈者乎”。春秋几路、何材，无实物可证。汉魏通行 17 道：望都东汉石盘 17×17（69 cm 见方）、邯郸淳《艺经》“纵横十七道，合二百八十九道”；隋唐后 19 道通行。棋盘有木、石、陶、瓷；棋子有卵石、陶、松绿石等。</p></div>
    <div class="blk"><div class="lab"><span>学者 · Bogost 2007</span><i>03</i></div><p class="q">游戏以“程序修辞”表达论证：规则与过程本身在说服人，邀请玩家探索规则所提供的可能性空间（ch. 1；pp. 28, 43）。</p></div>
    <div class="blk"><div class="lab"><span>贡献 · 回应与质疑</span><i>04</i></div><p>让同一张棋盘承载两种规则态度：孔子揖让而争，老聃让子不争；同时标明弈是据、17 道盘制与材质是推、简化规则是设（棋风亦为推）——<em>程序修辞也会把解释伪装成自然规则。</em></p></div>
  </div>
</div>
</div>

::foot::

史料：《左传》襄公二十五年；《论语》阳货 17.22、八佾 3.7、述而 7.6；邯郸淳《艺经》；马融《围棋赋》；韦昭《博弈论》；《道德经》第 8/22/78 章（思想底色）。考古：望都东汉石盘（17 道，69 cm 见方）；汉阳陵西汉陶盘残片；安阳隋张盛墓 19 道瓷盘。

<!--
294–354（1.0 分钟）

第四幕，庭院弈棋。这是五幕里最“好玩”的一幕，也最直接回应 Bogost。设计是一局 17 道围棋：你执黑先行，点交叉点落子，连子无气就被提，禁自杀、简单劫，随时可以收官。老聃执白的应手不是写死的台词，而是评分函数：优先有气、少提子、避免贴身缠斗——“不争”被写进规则里；孔子则不时以“其争也君子”点评。

这里要特别说明盘制与材质，免得让人以为 17 道盘就是春秋围棋。春秋只有“弈”存在的文字证据：《左传·襄公二十五年》（前548）“弈者举棋不定，不胜其耦”，《论语·阳货》17.22“不有博弈者乎？为之，犹贤乎已”。孔子并不排斥游戏，他还说“君子无所争……其争也君子”“游于艺”；老子讲“不争”“上善若水”“柔弱胜刚强”。但春秋的棋盘是几路、用什么材料，没有实物证据。目前最早的棋盘实物，是陕西汉阳陵南阙门遗址出土的西汉陶质棋盘残片——用铺地方砖刻线，残损严重，完整道数有争议，报道多称约 17 道。到东汉，河北望都一号墓出土完整的石质棋盘，17×17 道、边长约 69 厘米、高 14 厘米、四足带星位；三国魏邯郸淳《艺经》也明确说“棋局纵横各十七道，合二百八十九道，白黑棋子各一百五十枚”；西晋刘宝墓出土约 289 枚黑白卵石棋子，正与 17 道相配。此前还可能有更少道的棋盘：湖南湘阴唐墓的 15 道青瓷盘、内蒙古辽墓的 13 道盘，被认为是更早古制的遗存；到南北朝、隋唐，19 道才逐渐通行——北周敦煌写本《棋经》说“三百六十一道”，隋张盛墓出土白瓷 19 道棋盘。材质方面，棋盘有木（韦昭《博弈论》“一木之枰”）、石（望都）、陶或砖（阳陵）、瓷（隋唐），帝王还有犀角、玉石等贵重材质（梁武帝《围棋赋》）；棋子有卵石、陶、松绿石（曹操宗族墓）、木（扬雄《法言》“断木为棋”，未必专指围棋）等。所以，本原型用 17 道棋盘，取的是汉魏通行制式；但前 518 年没有棋盘实物，盘制仍是推论。禁自杀、简单劫、无贴目计分等规则，以及老聃的“不争”棋风，则是为十分钟演示做的简化与推论，不是考古复原。

Bogost 的程序修辞说：规则和过程本身在表达论证，玩家在规则给出的可能性空间里体验“事物如何运作”。但我们要质疑一点：规则不是自然事实，而是设计者的解释。所以我们把“弈有据、17 道盘制与材质是推、简化规则是设、棋风是推”都标出来——程序修辞也应当能看见自己的解释性。
-->

---
kicker: 07 · 第五幕 · 洛邑河边
minutes: 1.0
---

# 洛邑河边：最后一课不是答案，是只带走一句话。

<div class="body">
<div class="scene">
  <div class="left">
    <div class="shot">
      <img src="/images/demo-05-river.png" alt="第五幕洛邑河边：落日与河水，老聃与孔子立于岸边；面板显示三句赠言，已选良贾深藏若虚，并出现犹龙之叹与五幕账本总结" />
      <div class="cap"><b>可玩原型 · 第五幕 临水赠言</b><span>自建原型截图</span></div>
    </div>
    <div class="tagrow"><span class="tag e"><b>据</b>赠言 · 犹龙</span><span class="tag i"><b>推</b>河边送别</span><span class="tag x"><b>设</b>三选一 · 涟漪</span></div>
    <p class="snote"><b>怎么玩：</b>三句赠言任选其一：去骄气与多欲 / 良贾深藏若虚 / 仁人者送人以言；选择后河面起涟漪，孔子叹“其犹龙邪”，并展开五幕账本。</p>
  </div>
  <div class="four">
    <div class="blk red"><div class="lab"><span>设计 · 玩什么</span><i>01</i></div><p>黄昏洛水边，老子送行。你只能带走一句赠言；选择触发涟漪与“犹龙”之叹，随后展开全旅程账本：哪幕有据、哪幕是推、哪幕是设。</p></div>
    <div class="blk"><div class="lab"><span>历史 · 文化意义</span><i>02</i></div><p>《史记·孔子世家》记“富贵者送人以财，仁人者送人以言”；《老子韩非列传》记“良贾深藏若虚”“去子之骄气与多欲”及孔子“其犹龙邪”。“逝者如斯夫”（《论语·子罕》9.16）是后世回响，不入场。</p></div>
    <div class="blk"><div class="lab"><span>学者 · Chapman 2016</span><i>03</i></div><p class="q">游戏通过 heritage experience、reenactment 等方式提供接近历史的实践（pp. 173–230），但玩家的临场感始终是对过去的重构。</p></div>
    <div class="blk"><div class="lab"><span>贡献 · 回应与延伸</span><i>04</i></div><p>以“只带走一句”的仪式拒绝定论；五幕账本把情感体验与证据边界并置——这正是电影给不了、模拟却能教的历史谦逊。</p></div>
  </div>
</div>
</div>

::foot::

史料：《史记·孔子世家》《史记·老子韩非列传》；《道德经》第 8 章（思想底色）；《论语·子罕》9.16（后世回响，不入场）。

<!--
354–414（1.0 分钟）

第五幕，洛邑河边。黄昏，老子送行。设计上只有一件事：三句赠言，你只能带走一句——“去骄气与多欲”“良贾深藏若虚”“富贵者送人以财，仁人者送人以言”。你一点，河面起涟漪，孔子叹“吾今日见老子，其犹龙邪”，然后五幕账本展开。
这里我核对了出处：前两句和“犹龙”在《史记·老子韩非列传》；“富贵者送人以财，仁人者送人以言”在《史记·孔子世家》——一开始我放错了篇目，查原文本后改回来了。另外，“逝者如斯夫”虽然是《论语》里的名句，但它是孔子以后的话，我们只当后世回响，不放进前 518 年的场景里。河水本身呼应老子的“上善若水”。
Chapman 说游戏能提供 heritage experience、reenactment 这类接近历史的实践，但体验永远是重构。所以我们不在这幕给出“历史定论”，而是让玩家只带走一句、再回看账本：你刚才感动的那一幕，可能是推，也可能是设。
贡献在这里收束：最后一课不是答案，是让你意识到：一段文化记忆是如何被一层层写成的——包括今天正在写它的我们。
-->

---
kicker: 08 · 证据账本
minutes: 0.55
---

# 五幕之后：哪些是史料，哪些是我们造的？

<div class="body col">
<div class="ledger-table">

| 幕 | 据 · 有出处 | 推 · 据史料推论 | 设 · 为可玩而设 |
|---|---|---|---|
| 鲁城门 | 一乘车、两马、一竖子（《史记·孔子世家》） | 鲁城门、驻车场 | 行囊清单、界面 |
| 宋郑之野 | 孔子论礼语（《论语》《左传》引文） | 三处风土见闻 | 路线地形、一日三停、“后世回响”卡 |
| 周守藏室 | 守藏室之史；四则“吾闻诸老聃”（《史记》《礼记》） | 竹简木架、漆案 | 检索、默然权等 Agent 规则 |
| 庭院弈棋 | “弈”之存在（《左传》《论语》） | 汉魏 17 道盘制与材质；孔老棋风（争／不争） | 简化棋规与交互界面 |
| 洛邑河边 | 赠言、“犹龙”（《史记》两篇） | 洛水边送别场景 | 三选一、涟漪 |

</div>
<div class="frame hot"><span class="label">证据强度不均，正是设计要展示的</span><div class="text">
<p>Week 8 已建：<b>21 项要素</b>（据 11 · 推 6 · 设 4）、<b>28 段史料</b>（19 条来源，27 段前 518 年可检索）。Week 9 原型最少完成账本 <b>15 条</b>（据 5 · 推 6 · 设 4），四则礼案全问则据增至 8。守藏室最实，宋郑之野与河边最虚——我们没有把“虚”藏起来。</p>
</div></div>
</div>

::foot::

逐条依据：Week 8 `research/notes/evidence_matrix.md`；Week 9 `sources/processed/five_scenes_data.json`；原文见 `sources/raw/texts/`。

<!--
414–447（0.55 分钟）

这一页是整场展示的“良心”。五幕的证据强度并不相同：守藏室的守藏之史与四则问礼最实；车马、弈、赠言有据；但城门、风土、棋风、河边送别都是推论；行囊、路线、简化棋规、三选一则是为了可玩而设。Week 8 已经有 21 项要素和 28 段史料的分级；Week 9 的原型最少完成账本是 15 条：据 5、推 6、设 4。我们没有把“虚”的部分藏起来，而是让它成为玩家每次点击都会写入的账本。
-->

---
kicker: 09 · 学术对话
minutes: 0.75
---

# 三件文献，三种追问：文化记忆、历史游戏、程序修辞。

<div class="body">
<div class="scholars">
  <div class="sch hot">
    <div class="who">01 · 文化记忆</div>
    <h3>时尚 2025</h3>
    <div class="cite">《先秦两汉“孔子问礼于老子”文献用例》，《人文与社会科学学刊》1(3): 198–202</div>
    <div class="row"><span class="k">论点</span><p>汉代把“问礼”凝练为“孔子师老聃”，编入“帝王师”序列；背后是孔子地位、孔老关系与经学政治理想（pp. 198–201）。</p></div>
    <div class="row"><span class="k">与设计</span><p>解释五幕为何要把“师事”拆开：赞助者（南宫敬叔）、提问者（孔子）、档案权威（老聃）各归其位。</p></div>
    <div class="row"><span class="k">回应</span><p>把“师事”重放为车马、问案、弈棋、赠言五种具体关系，并追问“帝王师”叙事背后的物质条件。</p></div>
  </div>
  <div class="sch">
    <div class="who">02 · 历史游戏</div>
    <h3>Chapman 2016</h3>
    <div class="cite">Digital Games as History (Routledge, 2016)；论点/页码经 Rollinger 2019 书评核对</div>
    <div class="row"><span class="k">论点</span><p>游戏是 developer-historian 与 player-historian 共同“historying”的场所；区分现实主义/概念模拟（pp. 82–83）与 heritage、re-enactment、counterfactual 三类 affordances（pp. 173–264）。</p></div>
    <div class="row"><span class="k">与设计</span><p>“模拟即解释”：无文献的宋郑之野因此采用概念模拟（地图＋账本）。</p></div>
    <div class="row"><span class="k">延伸</span><p>给模拟加“据／推／设”来源层与最终账本，让玩家审计开发者-历史学家的选择。</p></div>
  </div>
  <div class="sch">
    <div class="who">03 · 程序修辞</div>
    <h3>Bogost 2007</h3>
    <div class="cite">Persuasive Games (MIT Press, 2007), ch. 1；pp. 28, 43 经 OA 引文核对</div>
    <div class="row"><span class="k">论点</span><p>游戏通过“程序修辞”——规则、过程与互动——表达论证；玩家探索规则提供的可能性空间，体验“事物如何运作”（pp. 28, 43）。</p></div>
    <div class="row"><span class="k">与设计</span><p>解释程序规则、时代拦截、欹器物理与礼弈规则如何作为“程序论证”。</p></div>
    <div class="row"><span class="k">质疑 / 延伸</span><p>规则本身也是解释：标出规则来源、让“争／不争”共存，使程序修辞成为复调辩论，而非单一说教。</p></div>
  </div>
</div>
</div>

::foot::

文献可及性：时尚 2025 已读 OA 全文；Chapman 2016 原书付费墙，经 Rollinger 2019（thersites 8, pp. 171–181）书评与 Chapman 2013 摘要核对；Bogost 2007 经作者官网与开放引文核对。详见 `research/references/references.md`。

<!--
447–492（0.75 分钟）

三件文献，三种追问。
第一，时尚 2025：她研究“孔子问礼于老子”在先秦两汉文献里怎么被用。结论是：这个故事被凝练成“孔子师老聃”，编进“帝王师”的序列，背后是经学家的政治理想。我们回应：把“师事”放回它被压缩之前的五种具体关系——车马赞助、田野观风、礼案问答、弈棋、赠言。
第二，Chapman 2016：游戏是 developer-historian 和 player-historian 一起制造历史意义的场所；他区分现实主义模拟与概念模拟，还提出 heritage、re-enactment、counterfactual 三类 affordances。我们延伸：既然模拟是解释，就把解释的来源层“据/推/设”做进界面，让玩家去审计开发者-历史学家。
第三，Bogost 2007：程序修辞——规则、过程本身在说服人，玩家在规则的可能性空间里体验事物如何运作。我们用它解释程序规则和礼弈；但也质疑：规则也是解释，所以要把规则的来源标出来，让“争/不争”同时在场。
需要说明：时尚 2025 我读了全文；Chapman 和 Bogost 的原书受付费墙限制，我用开放书评和引文核对了页码，投影片和 references 里都写清楚了。
-->

---
kicker: 10 · 技术架构（1/2）
minutes: 0.7
---

# 技术架构：让“史料—规则—模型—界面”各司其职。

<div class="body">
<div class="tech">
  <div class="layers">
    <div class="layer"><span class="k">展示层</span><div class="v"><b>DAIHUM Reslides</b>：React 19 + Vite + Markdown（Exhibit 主题）；本 deck、Presenter Mode 计时、iframe 嵌入。<span>为什么：Markdown 写讲稿快，React/iframe 能同屏跑原型。</span></div></div>
    <div class="layer"><span class="k">原型层<br>Week 9</span><div class="v"><b>原生 HTML/CSS/SVG/JS</b>：单文件五幕行旅；装车、观风、问礼、礼弈、赠言共用一个账本。<span>为什么：零依赖、离线稳、iframe 里即开。</span></div></div>
    <div class="layer"><span class="k">3D 交互<br>Week 8</span><div class="v"><b>Three.js + GLB</b>：Blockbench 9 个 .bbmodel → 131 KB GLB（37 节点）；第一人称 WASD、证据透视、注水试欹器。<span>为什么：浏览器零安装；低模可程序化生成、可手改。</span></div></div>
    <div class="layer"><span class="k">世界 / 数据<br>Week 8</span><div class="v"><b>Python 标准库 HTTP + SQLite</b>：19 来源 / 28 史料 / 21 要素；邻接、局部感知、欹器三态、时代错置拦截。<span>为什么：可查询、可审计、零部署依赖。</span></div></div>
    <div class="layer"><span class="k">智能<br>Week 8</span><div class="v"><b>DeepSeek Chat API + 两枚 SKILL.md + world.py</b>：模型只提议 JSON 动作；<b>程序规则</b>决定是否可行并留痕（7 次调用 $0.002734）。<span>为什么：让 Agent 自主，但不让模型篡改历史规则。</span></div></div>
    <div class="layer"><span class="k">离线渲染</span><div class="v"><b>Blender 5.4 Cycles</b>：4 张参考渲染，补足低模视觉（离线、非实时）。</div></div>
  </div>
  <div class="why">
    <div class="frame hot"><span class="label">为什么这样分工</span><div class="text"><p><b>模型提议，世界裁决，证据可查，界面可玩。</b>把“不可靠的智能”夹在可测试的程序边界之间。</p></div></div>
    <div class="frame"><span class="label">为什么用 Reslides</span><div class="text"><p>同一份 Markdown 既是讲稿也是 React 应用：可计时排练，也可用 iframe 现场操作原型。</p></div></div>
    <div class="frame"><span class="label">为什么先做离线原型</span><div class="text"><p>先验证五幕“手感”与账本，再决定哪些值得接入 3D/LLM 管线，避免昂贵返工。</p></div></div>
  </div>
</div>
</div>

::foot::

来源：Week 8 `README.md`、`research/design/design_doc.md`、`code/world.py`、`code/agents.py`、`code/build_db.py`；Week 9 `slides/public/demo/five-scenes.html`。

<!--
492–534（0.7 分钟）

技术架构分两层：上面是这次展示的 Reslides，下面是 Week 8 已建成的模拟系统，以及我们这次加的五幕离线原型。
最上面，Reslides 用 React 19 + Vite + Markdown，Exhibit 主题；好处是同一份 Markdown 既是讲稿又是 React 应用，能计时排练，也能用 iframe 把原型放在这一页。
原型层是这次新写的单文件 HTML/CSS/SVG/JS，五幕共用一个账本；零依赖、离线稳。
Week 8 的 3D 层是 Three.js + GLB：9 个 Blockbench 模型程序化生成，导出成 131 KB 的 GLB，浏览器打开就能第一人称走。
数据层是 Python 标准库 HTTP 加 SQLite：19 条来源、28 段史料、21 项要素；程序规则做邻接、局部感知、欹器三态、时代错置拦截。
智能层是 DeepSeek Chat API 加两枚 SKILL；关键是模型只提议 JSON 动作，程序规则决定能不能做，而且每次调用和美元成本都写进日志——7 次真实调用只花了约 0.0027 美元。最后 Blender Cycles 出离线参考图。
为什么这样分工？一句话：模型提议、世界裁决、证据可查、界面可玩。
-->

---
kicker: 11 · 技术架构（2/2）
minutes: 0.6
---

# 这套技术能做到什么，又在哪里止步？

<div class="body">
<div class="limit">
  <div class="frame hot"><span class="label red">能做到 · 已实现 + 原型</span><div class="text">
    <ul>
      <li><b>浏览器即开</b>：第一人称 3D 漫游、证据透视、注水试欹器（Week 8）；五幕互动离线可跑（Week 9 原型）。</li>
      <li><b>可审计</b>：每个 Agent 回答可回溯 SQLite 史料；每个场景与规则标出 据／推／设 并显示出处。</li>
      <li><b>可重复实验</b>：自由演算每次不同，但动作要经过程序规则检查；API 调用、tokens 与美元成本全留痕。</li>
      <li><b>可同屏展示</b>：Reslides + iframe 把可玩原型与论证放在一页，Presenter Mode 计时排练。</li>
    </ul>
    <div class="small">已验证：Playwright（msedge）走通原型全流程，控制台 0 报错；最少完成账本 15 条（据 5 · 推 6 · 设 4）。</div>
  </div></div>
  <div class="frame"><span class="label">限制 · 边界与未完成</span><div class="text">
    <ul>
      <li><b>视觉</b>：Blockbench 像素/方块风格；人物无逐肢体步态 IK；Blender 渲染只是离线参考，不是实时画面。</li>
      <li><b>智能</b>：DeepSeek 有延迟、成本（自由演算约 $0.006/分钟）与非确定性；时代词靠硬拦截＋提示词；检索是关键词而非语义。</li>
      <li><b>架构</b>：Python 本地单用户服务，无认证、无线上部署；iframe 依赖同源静态文件；Reslides 需 Node 与本地仓库。</li>
      <li><b>范围</b>：新增三幕目前是“可玩原型 + 设计规格”，尚未全部做成 3D Agent 场景；17×17 棋盘取汉魏制式（春秋无实物、盘制属推），棋规为简化，不是考古复原。</li>
    </ul>
    <div class="small">诚实区分：已实现（Week 8 洛邑院落 5 节点、双 Agent、证据库）· 原型（Week 9 离线五幕互动）· 设计规格（新场景的 3D/Agent 化）。</div>
  </div></div>
</div>
</div>

::foot::

限制与验证依据：Week 8 `questions.md`、`README.md`（困难及例子）、`code/agents.py` 计费口径；Week 9 `code/capture_demo.mjs` 自动走查结果。

<!--
534–570（0.6 分钟）

这套技术能做到什么？浏览器即开、可审计、可重复实验、可同屏展示。Week 8 的 3D 院落、双 Agent、证据库已经跑通；Week 9 的五幕原型也用 Playwright 自动走查过，零报错，最少完成账本 15 条。
但它的边界同样清楚：视觉是低模像素，人物没有逐关节步态；DeepSeek 有延迟、成本和非确定性，时代词靠硬拦截和提示词，检索是关键词不是语义；Python 是本地单用户服务，没有线上部署；五幕里新增的三幕目前是可玩原型加设计规格，还没全部做成 Week 8 级别的 3D Agent 场景；棋盘用汉魏 17 道制式（春秋无实物、盘制属推），棋规为简化，不是考古复原。我把“已实现、原型、设计规格”分开说，是因为一个诚实的模拟也应该对自己的技术边界诚实。
-->

---
kicker: 参考与延伸 · 备份页
minutes: 0
---

# 参考与延伸：三件文献、原始史料与工具。

<div class="body">
<div class="refs">
  <div>
    <h4>核心学术文献（三项）</h4>
    <p><b>时尚（2025）</b>《先秦两汉“孔子问礼于老子”文献用例》，《人文与社会科学学刊》1(3): 198–202。DOI: 10.70693/rwsk.v1i3.786（OA 全文已读；关键页 pp. 198–201）</p>
    <p><b>Adam Chapman（2016）</b> <i>Digital Games as History: How Videogames Represent the Past and Offer Access to Historical Practice</i>. Routledge. DOI: 10.4324/9781315732060（原书付费墙；论点与页码经 Rollinger 2019 书评核对）</p>
    <p><b>Ian Bogost（2007）</b> <i>Persuasive Games: The Expressive Power of Videogames</i>. MIT Press. DOI: 10.7551/mitpress/5334.001.0001（ch. 1；pp. 28, 43 经 OA 引文核对）</p>
    <h4 style="margin-top:12px">延伸线索（未纳入展示）</h4>
    <p class="sm">Galambos 2016《Confucius and Laozi at the altar》（西夏文写本，仅摘要）· 陈东 2016（汉画像石，仅摘要）· Yuliang Yang 2026 预印本（未经同行评议）</p>
  </div>
  <div>
    <h4>原始史料（全文见 sources/raw/texts）</h4>
    <p class="sm">《史记·孔子世家》《史记·老子韩非列传》《礼记·曾子问》《孔子家语·观周》《荀子·宥坐》《庄子·天运》《论语》（八佾 / 述而 / 子罕 / 阳货等）《春秋左氏传》（昭公十七年 / 襄公二十五年）《汉书·艺文志》《道德经》《礼记·礼运》。引文归属已逐条复核：如“富贵者送人以财，仁人者送人以言”出自《孔子世家》，“去骄气与多欲”“良贾深藏若虚”“犹龙”出自《老子韩非列传》。</p>
    <h4 style="margin-top:12px">项目与工具</h4>
    <p class="sm">Week 8 项目（只读）：<code>projects/week-08</code> · Week 9 原型：<code>slides/public/demo/five-scenes.html</code> · 投影片：<code>slides/slides.md</code> · DAIHUM Reslides：github.com/boan-anbo/reslides · 证据数据：<code>sources/processed/five_scenes_data.json</code></p>
    <h4 style="margin-top:12px">证据与延伸阅读</h4>
    <p class="sm">Week 8 <code>research/notes/evidence_matrix.md</code>（21 项要素 / 28 段史料）· Week 9 <code>research/notes/reading_notes.md</code>、<code>search_log.md</code>、<code>references.md</code> · Rollinger 2019 书评：thersites 8, pp. 171–181</p>
  </div>
</div>
</div>

<!--
备份页，不计入 10 分钟。Q&A 时按需调用：三项文献全文/可及性、原始文本、引文归属、Week 8 证据矩阵与 Week 9 五幕数据。
-->

---
kicker: Week 8 实机 · 备份页
minutes: 0
---

# Week 8 已实现：3D 洛邑院落、证据透视与双 Agent 账本。

<div class="body">
<div class="gallery">
  <div class="frame"><span class="label red">第一人称 · 洛邑院门初见孔子</span><img src="/images/week8_01_gate.png" alt="Week 8 实机截图：第一人称视角在洛邑院门看到孔子、马车与竖子" /><div class="cap">玩家即南宫敬叔，第一人称 WASD 行走、拖动环顾；Blockbench 低模人物与贴地路径。</div></div>
  <div class="frame"><span class="label red">周守藏室 · 老聃与竹简漆案</span><img src="/images/week8_03_archive.png" alt="Week 8 实机截图：走进周守藏室，老聃立于竹简架与漆几案之间" /><div class="cap">守藏室之史老聃：局部感知 + SQLite 史料检索 + DeepSeek 动作提议，由 world.py 按规则检查。</div></div>
  <div class="frame"><span class="label">后稷庙阶 · 注水试宥坐欹器</span><img src="/images/week8_05_yiqi.png" alt="Week 8 实机截图：庙阶前宥坐欹器注水至适中后转为端平" /><div class="cap">“虚则欹，中则正，满则覆”：规则状态机直接依据《荀子·宥坐》。</div></div>
  <div class="frame"><span class="label">Agent 感知 · 动作裁决 · 成本账本</span><img src="/images/week8_08_telemetry.png" alt="Week 8 实机截图：Agent 感知与 API 成本账本面板" /><div class="cap">每次真实调用的 prompt、动作 JSON、tokens 与美元成本逐笔留痕（7 次调用累计 $0.002734）。</div></div>
</div>
</div>

::foot::

截图：Week 8 `research/outputs/screenshots/`（只读引用，未改动 week-08 任何文件）。

<!--
备份页，不计入 10 分钟。若被问“Week 8 到底做出来了什么”，打开这一页：洛邑院门第一人称、守藏室老聃、庙阶欹器注水、Agent 感知与成本账本。全部是 Week 8 实机截图，与 Week 9 的五幕离线原型区分清楚。
-->
