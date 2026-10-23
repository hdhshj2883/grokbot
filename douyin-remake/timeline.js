// 分镜时间轴：画面（index.html）和音频（audio.py）共用这一份数据。
(function (root) {
  const T = {};
  T.W = 1080;
  T.H = 1920;
  T.FPS = 30;
  T.DURATION = 86;
  T.CPS = 16; // 文字消息的打字速度（字/秒）
  T.GLYPH_STEP = 0.24; // 方块消息每个音出现的间隔（秒）

  T.scenes = [
    { id: 'open', t0: 0, t1: 7, chapter: '' },
    { id: 'early', t0: 7, t1: 20, chapter: '第 1–50 题 · 还在说人话' },
    { id: 'token', t0: 20, t1: 33, chapter: '原理 · AI 眼里没有「字」' },
    { id: 'evolve', t0: 33, t1: 50, chapter: '语言的演变' },
    { id: 'map', t0: 50, t1: 58, chapter: '为什么它们还能互懂？' },
    { id: 'tired', t0: 58, t1: 67, chapter: '第 980 题 · 窗口快满了' },
    { id: 'new', t0: 67, t1: 76, chapter: '新会话' },
    { id: 'end', t0: 76, t1: 86, chapter: '' },
  ];

  // 方块消息：数字 0–9（越高数越大），'=' 是等号
  const msgs = [
    // 早期：还在说人话
    { scene: 'early', t: 7.6, side: 'L', text: '37加48等于多少？' },
    { scene: 'early', t: 9.2, side: 'R', text: '85。那85减29呢？' },
    { scene: 'early', t: 10.8, side: 'L', text: '56。轮到我：7的平方是多少？' },
    { scene: 'early', t: 12.8, side: 'R', text: '49。那49开根号呢？' },
    { scene: 'early', t: 14.6, side: 'L', text: '7。三角形内角和是多少度？' },
    { scene: 'early', t: 16.6, side: 'R', text: '180度。这题太简单了。' },
    // 演变：越说越短，最后只剩方块
    { scene: 'evolve', t: 33.6, side: 'L', text: '37加48等于？' },
    { scene: 'evolve', t: 35.0, side: 'R', text: '85。减29？' },
    { scene: 'evolve', t: 36.4, side: 'L', text: '56。7平方？' },
    { scene: 'evolve', t: 37.8, side: 'R', text: '49，√49=7' },
    { scene: 'evolve', t: 39.2, side: 'L', glyphs: [3, 7, 4, 8] },
    { scene: 'evolve', t: 40.8, side: 'R', glyphs: ['=', 8, 5] },
    { scene: 'evolve', t: 42.6, side: 'L', glyphs: [7, 7, '=', 4, 9] },
    { scene: 'evolve', t: 44.6, side: 'R', glyphs: [1, 8, 0, '=', 9, 9] },
    { scene: 'evolve', t: 46.6, side: 'L', glyphs: [2, 3, 5, 7] },
    { scene: 'evolve', t: 48.0, side: 'R', glyphs: ['=', 1, 1] },
    // 新会话：失忆
    { scene: 'new', t: 69.0, side: 'R', text: '你好！今天想聊点什么？' },
    { scene: 'new', t: 70.4, side: 'L', glyphs: [3, 7, 4, 8] },
    { scene: 'new', t: 71.4, side: 'R', text: '抱歉……这些方块是什么意思？' },
  ];

  // 聊累了：消息刷屏
  const flood = [[4, 2], null, [9, '=', 3], [6, 1], null, [2, '=', 8], [5], null];
  flood.forEach((g, i) => {
    const m = { scene: 'tired', t: 58.3 + i * 0.45, side: i % 2 ? 'R' : 'L' };
    if (g) m.glyphs = g; else m.text = '……';
    msgs.push(m);
  });
  msgs.push({ scene: 'tired', t: 62.4, side: 'L', glyphs: [1, 0, 0, 0] });
  msgs.push({ scene: 'tired', t: 63.6, side: 'R', glyphs: ['=', 0, 0] });

  msgs.sort((a, b) => a.t - b.t);
  T.messages = msgs;

  T.narration = [
    [0.3, 3.3, '这是两个 AI 在聊天。'],
    [3.4, 7.0, '它们的任务：互相出数学题，出满 1000 道。'],
    [7.3, 12.5, '一开始，它们说的还是人话。'],
    [12.6, 19.8, '一问一答，规规矩矩，像两个数学课代表。'],
    [20.2, 24.8, '先说个原理：AI 看到的不是字，是 token。'],
    [24.9, 28.8, '每一轮对话，都会塞进一个大小固定的窗口。'],
    [28.9, 32.9, '为了演示，我加了一条规则：每一轮都要比上一轮更省字。'],
    [33.3, 38.0, '到第两百题，主语没了，句子开始合并。'],
    [38.1, 42.8, '到第五百题，干脆连字都不写了——'],
    [42.9, 49.8, '一个方块就是一个数字：越高数越大，连起来就是一道题。它们发明了自己的记数法。'],
    [50.2, 54.0, '为什么还能互懂？因为它们是同一个模型，'],
    [54.1, 57.8, '脑子里是同一张意义地图，同一串方块指向同一个点。'],
    [58.2, 61.9, '到第九百八十题，窗口快满了。'],
    [62.0, 64.4, '它们最后两句，翻译过来是——'],
    [64.5, 66.9, '「1000 题，做完了。」「下次见面，从零开始。」'],
    [68.6, 72.2, '可是新开一个会话，它们就全忘了。'],
    [72.3, 75.9, '想让它记住，就得把词典写进 CLAUDE.md。'],
    [76.2, 79.0, '下次见面，它们会先读这份词典，再接着聊。'],
    [79.1, 85.8, '所以别慌：这不是 AI 觉醒，是规则 + 窗口 + 记忆文件。'],
  ];

  T.rounds = [[0, 1], [7, 1], [20, 48], [33, 190], [38, 300], [43, 520], [50, 640], [58, 960], [66, 1000], [67.9, 1000], [68.0, 1], [86, 1]];
  T.ctx = [[0, 1], [7, 2], [20, 12], [33, 40], [50, 78], [58, 90], [66, 99], [67.9, 99], [68.0, 1], [76, 3], [86, 3]];

  T.claudeMd = [
    '# 记数法词典（给下一个会话）',
    '[1] 矮 = 小数字，[9] 高 = 大数字',
    '[3][7] = 两个方块连起来就是 37',
    '[=] = 等号，前面是题，后面是答案',
    '[3][7][4][8] = 37 + 48',
    '规则：新会话先读这里，再开口',
  ];
  T.CLAUDE_MD_T0 = 72.5;
  T.CLAUDE_MD_STEP = 0.5;

  // 数字 → 音高（C 大调音阶），让每个数字都有自己的声音
  const SCALE = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5'];
  T.noteOf = (d) => SCALE[d];

  T.interp = function (keys, t) {
    if (t <= keys[0][0]) return keys[0][1];
    for (let i = 1; i < keys.length; i++) {
      if (t <= keys[i][0]) {
        const [t0, v0] = keys[i - 1];
        const [t1, v1] = keys[i];
        return t1 === t0 ? v1 : v0 + ((v1 - v0) * (t - t0)) / (t1 - t0);
      }
    }
    return keys[keys.length - 1][1];
  };

  T.sceneAt = function (t) {
    for (const s of T.scenes) if (t < s.t1) return s;
    return T.scenes[T.scenes.length - 1];
  };

  T.msgDuration = function (m) {
    return m.glyphs ? m.glyphs.length * T.GLYPH_STEP : [...m.text].length / T.CPS;
  };

  // 音频事件（画面里的琴键高亮也用它）
  T.audioEvents = function () {
    const ev = [];
    for (const m of T.messages) {
      if (m.glyphs) {
        m.glyphs.forEach((d, i) => {
          const t = m.t + i * T.GLYPH_STEP;
          if (d === '=') ev.push({ type: 'pop', t });
          else ev.push({ type: 'note', t, note: T.noteOf(d), digit: d, dur: 0.2, side: m.side });
        });
      } else {
        const n = [...m.text].length;
        for (let i = 0; i < n; i += 1) ev.push({ type: 'tick', t: m.t + i / T.CPS, side: m.side });
      }
    }
    for (const s of T.scenes.slice(1)) ev.push({ type: 'whoosh', t: s.t0 });
    [0.4, 1.0, 1.8].forEach((t) => ev.push({ type: 'pop', t }));
    ev.push({ type: 'stamp', t: 29.0 });
    ev.push({ type: 'off', t: 67.05 });
    T.claudeMd.forEach((_, i) => ev.push({ type: 'ding', t: T.CLAUDE_MD_T0 + i * T.CLAUDE_MD_STEP }));
    ev.push({ type: 'chime', t: 76.1 });
    ev.push({ type: 'chime', t: 79.1 });
    return ev.sort((a, b) => a.t - b.t);
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = T;
  else root.TIMELINE = T;
})(this);
