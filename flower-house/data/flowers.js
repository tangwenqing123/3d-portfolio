// 花语花房 · 五十花谱 — P0 五朵代表花
// 所有文案为原创/公版改写；古诗均为公版，标注作者与篇名。

export const ZONES = {
  spring: { name: "春之庭", label: "春", color: "#e7b6bd", order: 0 },
  summer: { name: "夏之池", label: "夏", color: "#9ec7b7", order: 1 },
  autumn: { name: "秋之野", label: "秋", color: "#d8a25c", order: 2 },
  winter: { name: "冬之室", label: "冬", color: "#b8c8d1", order: 3 },
  atrium: { name: "花艺厅", label: "艺", color: "#c9b07a", order: 4 }
};

export const FLOWERS = [
  {
    id: "mei",
    name: "梅",
    alias: "梅花 · 暗香",
    latin: "Prunus mume",
    family: "蔷薇科",
    origin: "中国",
    season: "早春",
    bloom: "1–3 月",
    zone: "spring",
    zoneName: "春之庭",
    tags: ["高洁", "坚韧", "暗香"],
    cardNote: "花房主人记：梅是不急着开的花，先把枝干站好，再慢慢开。",
    palette: {
      petal: "#f5ebe4",
      petalDeep: "#d99aa2",
      accent: "#b6505d",
      leaf: "#5f7356",
      branch: "#58463b",
      pot: "#d9d3c4",
      glow: "#ffe9d6"
    },
    model: { archetype: "branch", height: 0.92, blossoms: 24, petalCount: 5, layers: 1, spread: 0.5 },
    intro: {
      summary:
        "落叶小乔木，先花后叶，花五瓣，色白至淡粉，香气清幽。它耐寒、耐瘠，是早春最先醒来的花之一。",
      morphology:
        "树皮灰褐，小枝绿色；花单生或簇生，雄蕊多数，花萼五裂；果实为核果，初夏成熟。",
      care: "喜光、耐寒、怕积水。花后修剪病弱枝；夏季保持通风，秋季少施肥以促花芽。"
    },
    language: {
      zh: ["高洁", "坚韧", "傲骨"],
      en: ["noble purity", "resilience", "quiet strength"],
      note: "中国传统文化以梅为“四君子”之一，象征凌寒不屈；西方花语中梅并不常见。"
    },
    story: {
      title: "寿阳公主的梅花妆",
      body:
        "南朝宋的寿阳公主曾在梅树下小憩，一朵梅花落在她的额间，留下五瓣淡红的痕迹。宫中人觉得好看，便照着描成“梅花妆”。故事流传千年，梅也因此多了一层“清冷里藏着明媚”的意思。",
      source: "公版传说改写"
    },
    poem: {
      kind: "classical",
      title: "梅花",
      author: "王安石",
      dynasty: "宋",
      lines: ["墙角数枝梅，凌寒独自开。", "遥知不是雪，为有暗香来。"],
      source: "《临川先生文集》",
      verified: true
    },
    music: {
      scale: "pentatonic",
      root: 196.0,
      tempo: 52,
      timbre: "guqin",
      motif: [0, 2, 5, 9, 5, 2, 0, -5],
      description: "清冷古琴，像雪后疏枝上的暗香。"
    }
  },
  {
    id: "he",
    name: "荷",
    alias: "莲花 · 水芙蓉",
    latin: "Nelumbo nucifera",
    family: "莲科",
    origin: "亚洲热带与中国",
    season: "夏",
    bloom: "6–8 月",
    zone: "summer",
    zoneName: "夏之池",
    tags: ["纯洁", "清雅", "圆满"],
    cardNote: "花房主人记：荷是水里长出来的灯，越安静，越亮。",
    palette: {
      petal: "#f6e9e6",
      petalDeep: "#e2a0ad",
      accent: "#b56d7d",
      leaf: "#6f9a7e",
      branch: "#6d8f73",
      pot: "#cfd8ce",
      glow: "#e6f2e9"
    },
    model: { archetype: "lotus", height: 0.62, petals: 9, layers: 4, spread: 0.42 },
    intro: {
      summary:
        "多年生水生草本。根状茎即藕，叶盾形浮于水面，花单生，花瓣多层，晨开暮合，带着水汽的清香。",
      morphology:
        "叶柄长而中空，叶片圆形、盾状；花萼与花瓣层层展开，中心有莲蓬；地下茎节节相连。",
      care: "喜充足阳光与静水；盆栽保持 15–30 厘米水深，夏季勤灌，冬季防冻。"
    },
    language: {
      zh: ["纯洁", "清雅", "圆满"],
      en: ["purity", "serenity", "wholeness"],
      note: "佛教以莲为圣洁象征；周敦颐《爱莲说》写它“出淤泥而不染”，成为中国人最熟悉的荷之意象。"
    },
    story: {
      title: "并蒂莲",
      body:
        "老园丁说，并蒂莲是一茎上开出的两朵花，像两个人共用一口气。它不常出现，所以看见的人会把心愿说得很轻，怕惊动了水。后来“并蒂”成了同心、同福的隐喻，荷也就多了一层团圆的意思。",
      source: "公版民间意象改写"
    },
    poem: {
      kind: "classical",
      title: "晓出净慈寺送林子方",
      author: "杨万里",
      dynasty: "宋",
      lines: ["毕竟西湖六月中，风光不与四时同。", "接天莲叶无穷碧，映日荷花别样红。"],
      source: "《诚斋集》",
      verified: true
    },
    music: {
      scale: "pentatonic",
      root: 261.63,
      tempo: 46,
      timbre: "flute",
      motif: [0, 3, 5, 7, 5, 3, 0, -2],
      description: "水滴与竹笛，荷叶间一段慢板。"
    }
  },
  {
    id: "rose",
    name: "玫瑰",
    alias: "刺玫 · 徘徊花",
    latin: "Rosa rugosa",
    family: "蔷薇科",
    origin: "中国与东亚",
    season: "夏·秋",
    bloom: "5–9 月",
    zone: "autumn",
    zoneName: "秋之野",
    tags: ["爱情", "热情", "勇气"],
    cardNote: "花房主人记：玫瑰的刺不是拒绝，是提醒你慢一点靠近。",
    palette: {
      petal: "#e9b7b6",
      petalDeep: "#a93242",
      accent: "#a93242",
      leaf: "#5d7050",
      branch: "#6d4a3d",
      pot: "#d8c6b6",
      glow: "#ffe3d9"
    },
    model: { archetype: "rose", height: 0.82, petals: 7, layers: 4, spread: 0.34 },
    intro: {
      summary:
        "落叶灌木，羽状复叶，花单生或簇生，花瓣五枚或重瓣，色从浅粉到深红；花后可结蔷薇果。",
      morphology:
        "枝干常带皮刺；叶片有细锯齿，叶背灰绿；花托与花萼合成杯状，花瓣层层包卷。",
      care: "喜光、喜肥、怕闷根。春季修剪老枝，花后追肥；盆栽注意通风与排水。"
    },
    language: {
      zh: ["爱情", "热情", "勇气"],
      en: ["love", "passion", "courage"],
      note: "西方玫瑰是爱与美的象征；中国玫瑰（Rosa rugosa）更多关联香料、花茶与庭院。"
    },
    story: {
      title: "爱神的红花",
      body:
        "希腊神话里，爱神阿佛洛狄忒爱上凡人阿多尼斯。阿多尼斯在狩猎中受伤死去，爱神的眼泪与他的血落在泥土里，长出了深红的花。后来人们把玫瑰当作爱情的誓言：热烈，也带着一点不肯认输的疼。",
      source: "希腊神话改写"
    },
    poem: {
      kind: "original",
      title: "玫瑰",
      author: "花房主人",
      dynasty: "今",
      lines: ["铜瓶收晚照，深红不肯凋。", "风过香有信，一瓣抵长宵。"],
      source: "原创拟作",
      verified: true
    },
    music: {
      scale: "pentatonic",
      root: 220.0,
      tempo: 60,
      timbre: "strings",
      motif: [0, 4, 7, 4, 0, -3, 0, 4],
      description: "温暖弦乐，像花瓣一层层展开。"
    }
  },
  {
    id: "camellia",
    name: "山茶",
    alias: "茶花 · 耐冬",
    latin: "Camellia japonica",
    family: "山茶科",
    origin: "中国与日本",
    season: "冬·春",
    bloom: "1–4 月",
    zone: "winter",
    zoneName: "冬之室",
    tags: ["理想的爱", "谦逊", "耐久"],
    cardNote: "花房主人记：山茶替冬天守夜，雪化了也不声张。",
    palette: {
      petal: "#f2e6df",
      petalDeep: "#cf6a6d",
      accent: "#c0575e",
      leaf: "#39543f",
      branch: "#65483a",
      pot: "#cdc6b7",
      glow: "#ffe6d8"
    },
    model: { archetype: "camellia", height: 0.84, petals: 8, layers: 4, spread: 0.36 },
    intro: {
      summary:
        "常绿灌木或小乔木，叶革质有光泽，花单生或簇生，花瓣多层，中心雄蕊明显；冬春开花，花期长。",
      morphology:
        "叶片椭圆、边缘有细锯齿；花萼五片，花瓣厚实，颜色从白、粉到深红；果实为蒴果。",
      care: "喜半阴、喜微酸性土，忌暴晒与积水；夏季遮阴，冬季保持 5℃ 以上。"
    },
    language: {
      zh: ["理想的爱", "谦逊", "耐久"],
      en: ["ideal love", "humility", "endurance"],
      note: "山茶在东亚文化里常与“耐冬”“守候”相连；西方则把白色山茶视为含蓄的爱。"
    },
    story: {
      title: "雪夜山茶",
      body:
        "旧时江南的花农说，山茶是替冬天守夜的花。雪压下来，别的花都睡了，它把花瓣一层层收好，第二天太阳一照，又红得干干净净。所以山茶的花语里，除了“理想的爱”，还有“耐久”和“不声张的体面”。",
      source: "原创"
    },
    poem: {
      kind: "original",
      title: "山茶",
      author: "花房主人",
      dynasty: "今",
      lines: ["雪重枝犹直，红深影自迟。", "不争春早晚，开在岁寒时。"],
      source: "原创拟作",
      verified: true
    },
    music: {
      scale: "pentatonic",
      root: 174.61,
      tempo: 50,
      timbre: "bell",
      motif: [0, 2, 4, 7, 4, 2, 0, -5],
      description: "低音铃与暖弦，雪夜里的一朵红花。"
    }
  },
  {
    id: "lily",
    name: "百合",
    alias: "强瞿 · 百年好合",
    latin: "Lilium",
    family: "百合科",
    origin: "北半球温带",
    season: "夏",
    bloom: "6–8 月",
    zone: "atrium",
    zoneName: "花艺厅",
    tags: ["纯洁", "百年好合", "庄严"],
    cardNote: "花房主人记：百合不低头，也不抢话，只是把光接住。",
    palette: {
      petal: "#f8f1e7",
      petalDeep: "#ecd9b8",
      accent: "#c39a4f",
      leaf: "#7c9464",
      branch: "#7c9464",
      pot: "#ded6c7",
      glow: "#fff3d9"
    },
    model: { archetype: "lily", height: 1.0, petals: 6, layers: 2, spread: 0.4 },
    intro: {
      summary:
        "多年生草本，地下有鳞茎；叶披针形，花大而香，喇叭形，六枚花被片，雄蕊六枚，姿态端正。",
      morphology:
        "茎直立，叶互生或轮生；花被片基部蜜腺明显，花色从纯白、奶油到橙红；果实为蒴果。",
      care: "喜光、喜疏松肥沃土，忌积水；生长期保持湿润，花后剪残花，秋季补磷钾。"
    },
    language: {
      zh: ["纯洁", "百年好合", "庄严"],
      en: ["purity", "devotion", "rebirth"],
      note: "西方圣母百合象征纯洁；中文里“百合”谐音“百年好合”，成为婚礼上最常被引用的花。"
    },
    story: {
      title: "赫拉的百合",
      body:
        "希腊神话里，赫拉在睡梦中哺育赫拉克勒斯，乳汁溅到天空成了银河，落在地上的那一滴长成了百合。所以百合在西方常被放在圣坛与婚礼上：它不喧哗，却把“洁净”和“新生”说得很清楚。",
      source: "希腊神话改写"
    },
    poem: {
      kind: "original",
      title: "百合",
      author: "花房主人",
      dynasty: "今",
      lines: ["白瓷承露重，六瓣向光开。", "不言百年事，香从静处来。"],
      source: "原创拟作",
      verified: true
    },
    music: {
      scale: "pentatonic",
      root: 293.66,
      tempo: 56,
      timbre: "flute",
      motif: [0, 3, 7, 12, 7, 3, 0, -2],
      description: "长笛与弦乐，向上开放的一束光。"
    }
  }
];

export const FLOWERS_BY_ID = Object.fromEntries(FLOWERS.map((f) => [f.id, f]));

export function getFlower(id) {
  return FLOWERS_BY_ID[id] || FLOWERS[0];
}

export function neighbors(id) {
  const i = FLOWERS.findIndex((f) => f.id === id);
  const prev = FLOWERS[(i - 1 + FLOWERS.length) % FLOWERS.length];
  const next = FLOWERS[(i + 1) % FLOWERS.length];
  return { prev, next, index: i };
}

// 五十花谱完整花单（P0 只绽放 5 种，其余以“待放”出现在花谱墙）
export const PLANNED_FLOWERS = [
  "梅", "桃", "杏", "梨", "海棠", "玉兰", "迎春", "杜鹃", "丁香", "紫藤",
  "荷", "睡莲", "栀子", "茉莉", "石榴", "绣球", "芍药", "月季", "玫瑰", "蔷薇",
  "桂", "菊", "芙蓉", "木槿", "万寿菊", "波斯菊", "向日葵", "蒲公英", "雏菊", "桔梗",
  "山茶", "水仙", "腊梅", "君子兰", "仙客来", "蝴蝶兰", "石斛", "马蹄莲", "铃兰", "风信子",
  "百合", "郁金香", "康乃馨", "满天星", "勿忘我", "鸢尾", "洋桔梗", "天竺葵", "三色堇", "薰衣草"
];
