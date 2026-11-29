// Writes timeline.json (all timed events) for music.py, so sounds land on the picture.
const fs = require("fs"), path = require("path");
const T = require("./timeline.js").build();
const r = x => +x.toFixed(3);
const out = {
  duration: T.duration,
  open: T.pages[0].t0,
  turns: T.turns.map(x => [r(x.t0), r(x.t1)]),
  writes: T.writes.map(x => [r(x.t0), r(x.t1)]),
  draws: T.draws.map(x => [r(x.t0), r(x.t1)]),
  fills: T.fills.map(x => [r(x.t0), r(x.t1)]),
  events: T.events.map(e => ({ type: e.type, t0: r(e.t0), t1: r(e.t1) })),
  calm: r(T.pages.find(p => p.key === "calm").land),
  end: r(T.pages.find(p => p.key === "end").land),
};
fs.writeFileSync(path.join(__dirname, "timeline.json"), JSON.stringify(out));
console.log("timeline.json:", out.writes.length, "writes,", out.turns.length, "turns,", out.duration, "s");
