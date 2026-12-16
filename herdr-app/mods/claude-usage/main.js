import { View, div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { readTextFile, watchFolder, appHome, layout, theme, exec, checking } from "herdr";

// Claude plan limits: { at, limits: [{ key, label, pct, resets }] }, times in ms. Written by
// tools/claude-usage-fetch.py, which this mod runs every few minutes, and refreshed in between
// by tools/claude-usage-statusline.py each time Claude Code redraws its status line.
const EVERY = 5 * 60 * 1000;
const dir = () => `${appHome()}/data/claude-usage`;
const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

function clock(d) {
  const h = d.getHours(), m = d.getMinutes();
  return `${h % 12 || 12}:${m < 10 ? "0" : ""}${m} ${h < 12 ? "AM" : "PM"}`;
}

function resetText(resets, now) {
  if (!resets) return "";
  if (resets <= now) return "reset";
  const d = new Date(resets);
  return resets - now < 20 * 3600 * 1000 ? clock(d) : `${DAYS[d.getDay()]} ${clock(d)}`;
}

function ago(ms) {
  const m = Math.floor(ms / 60000);
  return m < 1 ? "just now" : m < 60 ? `${m}m ago` : m < 1440 ? `${Math.floor(m / 60)}h ago` : `${Math.floor(m / 1440)}d ago`;
}

function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

export default class ClaudeUsage extends View {
  init(_props, cx) {
    this.data = null;
    cx.timer.every(60000, (cx) => cx.notify());
    this.fetch();
    cx.timer.every(EVERY, () => this.fetch());
    cx.spawn(async (cx) => {
      for (;;) {
        try { this.data = JSON.parse((await readTextFile(`${dir()}/usage.json`)) ?? "null"); } catch {}
        cx.notify();
        await watchFolder(dir());
      }
    });
  }

  // The file watch above picks up what the fetcher writes.
  fetch() {
    if (checking() || this.fetching) return;
    this.fetching = true;
    exec(`${appHome()}/tools/claude-usage-fetch.py`, [], { timeout: 30000 }).catch(() => {}).then(() => { this.fetching = false; });
  }

  render() {
    const t = theme(), now = Date.now();
    const narrow = (find(layout(), "sidebar")?.size?.px ?? Infinity) < 160;
    // A limit whose window has rolled over since the last reading starts again from zero.
    const limits = (this.data?.limits ?? []).map((l) => (l.resets && l.resets <= now ? { ...l, pct: 0 } : l));
    const tone = (pct) => (pct >= 90 ? t.blocked : pct >= 70 ? t.ansi3 : t.accent);
    const bar = (l) => div().w_full().h(4).rounded(2).bg(t.hover).overflow_hidden()
      .child(div().h_full().rounded(2).bg(tone(l.pct)).w(`${Math.max(l.pct > 0 ? 2 : 0, Math.min(100, l.pct))}%`));
    const frame = v_flex().size_full().border_t(1).border_color(t.border);

    if (narrow) {
      return frame.items_center().justify_center().gap(7)
        .children(limits.map((l) => div().id(`usage-${l.key}`).w(26).child(bar(l))));
    }

    const header = h_flex().id("usage-refresh").h(28).pl(16).pr(14).flex_none().items_center().justify_between().text_size(11.5).text_color(t.dim)
      .cursor_pointer().on_click(() => this.fetch())
      .child("Claude usage")
      .when(Boolean(this.data?.at), (e) => e.child(div().text_size(10.5).child(ago(now - this.data.at))));
    const row = (l) => v_flex().id(`usage-${l.key}`).px(16).gap(5)
      .child(h_flex().items_center().gap(6).text_size(12)
        .child(div().flex_none().text_color(t.muted).child(l.label))
        .child(div().flex_1().min_w(0).truncate().text_size(10.5).text_color(t.dim).child(resetText(l.resets, now)))
        .child(div().flex_none().text_size(11.5).text_color(l.pct >= 70 ? tone(l.pct) : t.foreground).child(`${Math.floor(l.pct)}%`)))
      .child(bar(l));
    const empty = div().px(16).text_size(11.5).text_color(t.dim).child("Waiting for Claude Code…");
    return frame.child(header).child(v_flex().flex_1().gap(9).children(limits.length ? limits.map(row) : [empty]));
  }
}
