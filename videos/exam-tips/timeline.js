/* timeline.js — "My Exam Plan": the script (SCRIPT.md) as timed data.
 * Shared by scene.html (picture) and export-timeline.js → timeline.json → music.py (sound).
 */
(function (root) {
  const CONTENT = {
    serious: { num: "", title: ["This time matters"], body: ["Every day counts —", "today's effort is tomorrow's joy."], doodle: "calendar" },
    tip1: { num: "1", title: ["Plan your time"], body: ["Make a realistic study timetable,", "one subject at a time."], doodle: "schedule" },
    tip2: { num: "2", title: ["Study with focus"], body: ["Study in focused blocks,", "and take a break when you need it."], doodle: "bookTea" },
    tip3: { num: "3", title: ["Sleep is part", "of studying"], body: ["A rested mind remembers more —", "skip the all-nighter."], doodle: "moon" },
    tip4: { num: "4", title: ["Fuel your body"], body: ["Eat well and drink", "plenty of water."], doodle: "apple" },
    tip5: { num: "5", title: ["Put your phone away"], body: ["Study time is yours alone —", "messages can wait."], doodle: "phone" },
    tip6: { num: "6", title: ["Ask for help"], body: ["Not sure about something?", "Ask your teachers —", "we're here for you."], doodle: "hand" },
    tip7: { num: "7", title: ["On exam day"], body: ["Read each question carefully,", "start with what you know,", "then check your answers."], doodle: "exam" },
    tip8: { num: "8", title: ["Feeling nervous?"], body: ["That's completely normal.", "Take a deep breath."], doodle: "breathe" },
    tip9: { num: "9", title: ["Don't compare"], body: ["Compare yourself only", "with who you were yesterday."], doodle: "steps" },
    calm: { num: "", title: ["Your grade doesn't", "define you"], body: ["Your effort makes the difference,", "and we are all here for you."], doodle: "sprout" },
    end: { num: "", title: ["I've got this"], body: ["Good luck to all our students"], school: "Ellesmere College Riyadh", doodle: "" },
  };
  const ORDER = ["serious", "tip1", "tip2", "tip3", "tip4", "tip5", "tip6", "tip7", "tip8", "tip9", "calm", "end"];
  const PAGE_DUR = { serious: 8.0, tip6: 7.0, tip7: 7.0, tip8: 15.8, calm: 10.0, end: 11.5 };   // tips default 6.4s
  const COVER_HOLD = 4.0, OPEN_DUR = 2.2, TURN_DUR = 1.4;
  const BREATH = { inhale: 2.6, exhale: 2.6, cycles: 2 };

  function build() {
    const pages = [], writes = [], turns = [], draws = [], fills = [], events = [];
    let t = COVER_HOLD;
    ORDER.forEach((key, i) => {
      const c = CONTENT[key];
      const turnDur = i === 0 ? OPEN_DUR : TURN_DUR;
      const p = { key, i, t0: t, turnDur, land: t + turnDur, dur: PAGE_DUR[key] || 6.4, title: [], body: [] };
      if (i > 0) turns.push({ t0: t, t1: t + turnDur }); else events.push({ type: "open", t0: t, t1: t + turnDur });
      let w = p.land + 0.15;
      const lineDur = key === "end" ? 1.3 : 0.7;
      c.title.forEach(() => { p.title.push({ t0: w, t1: w + lineDur }); writes.push({ t0: w, t1: w + lineDur }); w += lineDur + 0.05; });
      p.underline = { t0: w, t1: w + 0.35 }; w += 0.4;
      c.body.forEach((_, k) => {
        const d = key === "end" ? 1.0 : 0.85;
        p.body.push({ t0: w, t1: w + d }); writes.push({ t0: w, t1: w + d }); w += d + 0.05;
        if (k === 0 && c.doodle && c.doodle !== "breathe") p.draw = { t0: w - 0.1, t1: w + 1.25 };
      });
      if (key === "end") { p.school = { t0: w + 0.2, t1: w + 1.2 }; writes.push(p.school); }
      if (p.draw) { draws.push(p.draw); p.fill = { t0: p.draw.t1 - 0.1, t1: p.draw.t1 + 0.45 }; fills.push(p.fill); }
      if (key === "tip4") { p.glass = { t0: p.draw.t0 + 0.2, t1: p.draw.t0 + 2.6 }; events.push({ type: "pour", ...p.glass }); }
      if (key === "tip5") { p.phone = { t0: p.land + 0.35, t1: p.land + 0.95 }; events.push({ type: "flip", ...p.phone }); }
      if (key === "tip8") {
        p.breath = [];
        let b = w + 0.4;
        for (let k = 0; k < BREATH.cycles; k++) {
          p.breath.push({ phase: "in", t0: b, t1: b + BREATH.inhale }); b += BREATH.inhale;
          p.breath.push({ phase: "out", t0: b, t1: b + BREATH.exhale }); b += BREATH.exhale;
        }
        p.breath.forEach(x => events.push({ type: "breathe-" + x.phase, t0: x.t0, t1: x.t1 }));
        p.breathStart = w;
      }
      if (key === "calm") events.push({ type: "swell", t0: p.land, t1: p.land + 4 });
      p.t1 = t + p.dur;
      pages.push(p);
      t = p.t1;
    });
    const duration = Math.ceil(t);
    return { CONTENT, ORDER, pages, writes, turns, draws, fills, events, duration, COVER_HOLD, OPEN_DUR };
  }

  const API = { build, CONTENT, ORDER };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.Timeline = API;
})(typeof window !== "undefined" ? window : globalThis);
