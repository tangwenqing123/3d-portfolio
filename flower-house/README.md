# 花语花房 · 五十花谱（P0）

一座东方治愈手办风的拱顶玻璃花房。P0 先绽放 5 朵代表花（梅、荷、玫瑰、山茶、百合），每朵花配一张「花语档案卡」：植物介绍、花语、故事、公版古诗 / 原创拟作、程序化音乐。

> 这是可运行的 P0 原型，不是最终美术成品。已按你选择的「黏土/纸艺微缩」方向完成第一轮：哑光纯色实体花瓣、同心层叠玫瑰、山茶中心花瓣、拱顶玻璃花房与黄昏灯光。玫瑰/山茶的 Botanical 结构、叶片排列与 draw calls 仍是 P1 重点。

## 运行

```bash
cd flower-house
python -m http.server 8781
# 花房：  http://127.0.0.1:8781/
# 详情：  http://127.0.0.1:8781/flower.html?id=mei
# 形体研究：http://127.0.0.1:8781/shape-study.html?id=mei
```

全部资源本地化（Three.js r186 在 `libs/three/`），断网可开。需要本地 HTTP 服务，因为使用了 ES Modules。

## 目录

| 路径 | 说明 |
|---|---|
| `index.html` / `house.js` | 拱顶玻璃花房主场景、5 盆花、档案卡、环境音、自动旋转 |
| `flower.html` / `detail.js` | 单花微距详情页、五页签档案卡、程序化音乐、前后导航 |
| `shape-study.html` / `shape-study.js` | 单花形体研究页（开发/验收用，不对外） |
| `data/flowers.js` | 5 条结构化数据 + 50 种花单 |
| `shared/flower-sculpt.js` | 参数化花工厂：实体花瓣、花萼、雄蕊/花药、雌蕊、变半径枝干、叶、盆 |
| `shared/flower-factory.js` | 旧版花工厂（保留作对比，P0 已不再使用） |
| `shared/materials.js` | 木/陶/玻璃/苔藓/土壤/花瓣脉络/bump 材质 |
| `shared/scene-kit.js` | 舞台、三点光、轨道控制、贴地阴影、铭牌、粒子 |
| `shared/audio.js` | Web Audio 程序化音乐：每花一段动机 + 花房环境声 |
| `shared/card.js` | 档案卡 UI（识/语/事/诗/音） |
| `shared/styles.css` | 纸张卡片、花房 UI、移动端底部抽屉 |

## 数据格式

```json
{
  "id": "mei", "name": "梅", "latin": "Prunus mume",
  "family": "蔷薇科", "season": "冬", "bloom": "1–3 月", "zone": "spring",
  "tags": ["高洁", "坚韧", "暗香"],
  "palette": { "petal": "#f5ebe4", "petalDeep": "#d99aa2", "accent": "#b6505d", "leaf": "#5f7356", "pot": "#d9d3c4" },
  "intro": { "summary": "...", "morphology": "...", "care": "..." },
  "language": { "zh": ["高洁","坚韧","傲骨"], "en": ["..."] , "note": "..." },
  "story": { "title": "...", "body": "...", "source": "公版传说改写" },
  "poem": { "kind": "classical", "title": "梅花", "author": "王安石", "dynasty": "宋",
            "lines": ["..."], "source": "《临川先生文集》", "verified": true },
  "music": { "scale": "pentatonic", "root": 196, "tempo": 52, "timbre": "guqin", "motif": [0,2,5,9,5,2], "description": "..." },
  "model": { "archetype": "branch", "height": 0.92 }
}
```

- 花语为常见文化共识的原创短句；故事为公版传说/神话的原创改写；诗为公版古诗或明确标注「原创拟作」。
- 音乐完全程序化，无外部音频；点击档案卡「音」页签后开始播放，符合浏览器手势策略。

## 本轮（P0）完成了什么

1. **形体**：花瓣从 2D 挤出纸片改为**球面参数化实体花瓣**（杯状/卷边/中脉），补上花萼、花药簇、变半径枝干、树皮 bump、叶与盆；玫瑰/山茶/荷/百合均接入新工厂。
2. **材质**：花瓣脉络 map + bump + matte 黏土质感；叶/木/陶/苔藓加入 bump；玻璃加入 sheen 纹理与反射。
3. **花房**：从木格栅亭子改为**拱顶玻璃花房**（玻璃拱 + 木肋 + 纵向檩条 + 后玻璃墙），拆除挡视线的前门框。
4. **光照**：`PCFSoftShadowMap` → `PCFShadowMap`；点光改为 candela（16–42）；暖主光 + 冷补光 + 轮廓光 + 冠顶 SpotLight；静态阴影冻结。
5. **构图**：石台/木台、中央喷泉与兔子、长凳、花篮、花桶、卵石/草簇/落叶/苔藓、藤蔓、暖灯、深色黄昏背景。
6. **档案卡**：五页签、竖排诗、花语标签、程序化音乐波形、上一朵/下一朵/返回花房。
7. **验收**：5 个详情页 + 花房 + 卡片 + 音频实测，详见 `qa/out/`。

## P0 验收（2026-12-02）

| 项 | 结果 |
|---|---|
| 花房页面 | 0 pageerror；卡片打开/关闭通过；加载后阴影冻结 |
| 5 个详情页 | 0 pageerror；卡片内容正确；音频 `ctx=running`、`playing=<id>` |
| 详情三角形 | 梅 68 万 / 荷 8.1 万 / 玫瑰 8.5 万 / 山茶 14.4 万 / 百合 3.5 万 |
| 花房 | 51.4 万三角形 / 577 draw calls / 285 geometries / 46 textures |
| 运行 | 本地 HTTP；Three.js r186 本地；断网可开 |
| 已知问题 | 玫瑰/山茶花瓣层次仍偏“杯状”；叶片偏简洁；花房 draw calls 高于桌面预算 300；headless 首次加载约 12s（软件 GL） |

截图：`qa/out/house_clay.png`、`qa/out/clay_rose.png`、`qa/out/clay_camellia.png`、`qa/out/qa_detail_mei.png`。

## 下一步（P1，需要先定美术目标）

当前最大瓶颈不是代码，而是**没有一张明确的风格参考**。继续盲调程序化花瓣会来回摆动。建议二选一：

- **A. 黏土/纸艺微缩（已选定，当前方向）**：哑光纯色实体花瓣、更少花瓣、更干净轮廓、粉彩；玫瑰已改同心层叠，山茶补中心花瓣。
- **B. Fable 式树脂手办**：若以后想升级，需要 1–3 张参考图做 look-dev。

P1 任务清单：
1. 为玫瑰/山茶各做一张“形体卡”（轮廓、层数、颜色、花心），按卡锁死形状。
2. 叶片改为带叶柄的独立小叶，玫瑰复合叶加叶柄，去掉“串豆”感。
3. 合并/实例化花房梁架与小道具，把 draw calls 从 577 压到 ≤300。
4. 加入“花语档案”总览页（50 格）与 50 花数据填充。
5. 按 `threejs-aaa-graphics-builder` 视觉评分卡逐项 ≥2.3，再谈“惊艳”。

## 技能与流程

- `diagnosing-superpowers`：把“丑”拆成形体/材质/光照/构图/比例/流程六层，定位到具体代码。
- `threejs-geometry`：自定义 BufferGeometry、球面参数化花瓣、变半径扫掠枝干、InstancedMesh。
- `threejs-materials`：MeshPhysicalMaterial/StandardMaterial、sheen、clearcoat、bump、envMap。
- `threejs-textures`：CanvasTexture 脉络/bump/玻璃 sheen，sRGB 与 NoColorSpace 分工。
- `threejs-lighting`：三点光、PCF 阴影、candela 点光、SpotLight、静态阴影冻结。
- `threejs-aaa-graphics-builder`：先形体后材质再光照的顺序、视觉评分卡、渲染预算。

## 内容与版权

- 古诗为公版；故事为公版传说/神话的原创改写；花语为原创短句；音乐为原创程序化音频；3D 为程序化生成。
- P0 仅用于作品集原型；对外发布前建议补一张来源清单与 LICENSE。
