import { View, div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { exec, appHome, layout, theme, window, checking, props } from "herdr";

// This Mac at a glance: CPU, memory, GPU and disk. Click CPU or Memory for the processes using
// the most of it. tools/machine-stats.py takes each reading (about a second); it runs only while this
// panel is on screen and Herdr is visible.
const EVERY = 3000, HISTORY = 48;

function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

function bytes(n) {
  if (n >= 1 << 30) return `${(n / (1 << 30)).toFixed(n >= 10 * (1 << 30) ? 0 : 1)} GB`;
  if (n >= 1 << 20) return `${Math.round(n / (1 << 20))} MB`;
  return `${Math.round(n / 1024)} KB`;
}

export default class MachineTop extends View {
  init(_props, cx) {
    this.data = null; this.history = []; this.busy = false; this.open = null;
    this.read(cx);
    cx.timer.every(EVERY, (cx) => this.read(cx));
  }

  shown() {
    const w = window(), block = props()?.block;
    if (w && !w.visible) return false;
    if (!block) return true;
    const root = layout(), panel = find(root, "panel"), body = find(root, "panel-body");
    return !panel?.hidden && body?.active === block;
  }

  read(cx) {
    if (checking() || this.busy || !this.shown()) return;
    this.busy = true;
    exec(`${appHome()}/tools/machine-stats.py`, [], { timeout: 15000 }).then((r) => {
      const data = JSON.parse(r.stdout);
      this.data = data;
      this.history.push(data.cpu?.pct ?? 0);
      if (this.history.length > HISTORY) this.history.shift();
    }).catch(() => {}).then(() => { this.busy = false; cx.notify(); });
  }

  render() {
    const t = theme(), d = this.data;
    if (!d) return div().size_full().p(16).text_size(12).text_color(t.dim).child("Reading…");
    const tone = (pct) => (pct >= 90 ? t.blocked : pct >= 70 ? t.ansi3 : t.accent);
    const bar = (pct, color) => div().w_full().h(4).rounded(2).bg(t.hover).overflow_hidden()
      .child(div().h_full().rounded(2).bg(color ?? tone(pct)).w(`${Math.max(pct > 0 ? 1.5 : 0, Math.min(100, pct))}%`));
    // CPU and Memory open the list of what is using them; GPU and Disk have no such list.
    const meter = (id, label, pct, detail, items) => v_flex().id(`meter-${id}`).gap(5).px(8).py(6).rounded(8)
      .when(Boolean(items), (e) => e.cursor_pointer().hover((s) => s.bg(t.hover)).when(this.open === id, (e) => e.bg(t.hover))
        .on_click((_e, cx) => { this.open = this.open === id ? null : id; cx.notify(); }))
      .child(h_flex().items_center().gap(6).text_size(12)
        .child(div().flex_none().text_color(t.muted).child(label))
        .child(div().flex_1().min_w(0).truncate().text_size(10.5).text_color(t.dim).child(detail ?? ""))
        .child(div().flex_none().text_size(11.5).text_color(pct >= 70 ? tone(pct) : t.foreground).child(`${Math.round(pct)}%`)))
      .child(bar(pct))
      .when(Boolean(items) && this.open === id, (e) => e.child(v_flex().pt(6).children(items ?? [])));
    const title = (text, right) => h_flex().h(24).items_center().justify_between().text_size(11.5).text_color(t.dim)
      .child(text).when(Boolean(right), (e) => e.child(div().text_size(10.5).child(right ?? "")));

    // CPU over the last couple of minutes, newest on the right.
    const peak = Math.max(25, ...this.history);
    const spark = h_flex().h(30).w_full().gap(1).items_end()
      .children(Array.from({ length: HISTORY }, (_, i) => {
        const v = this.history[i - (HISTORY - this.history.length)];
        return div().flex_1().rounded(1).bg(v === undefined ? t.hover : tone(v)).h(v === undefined ? 1 : Math.max(1, Math.round(30 * v / peak)));
      }));

    // Rows use the scale of the meter above them: percent of all the cores, percent of all the
    // memory. So the rows add up to (at most) the meter, and a full bar is the whole machine.
    const list = (kind, items, value, share) => {
      return items.map((p) => v_flex().id(`${kind}-${p.pid}`).gap(3).py(3)
        .child(h_flex().items_center().gap(6).text_size(12)
          .child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(p.name))
          .when(Boolean(p.app), (e) => e.child(div().flex_none().max_w(90).truncate().text_size(10.5).text_color(t.dim).child(p.app ?? "")))
          .child(div().flex_none().w(96).flex().justify_end().text_size(11.5).text_color(t.muted).child(value(p))))
        .child(div().w_full().h(2).rounded(1).bg(t.hover).child(div().h_full().rounded(1).bg(t.accent).w(`${Math.min(100, 100 * share(p))}%`))));
    };

    // One column per core, each to the same 0–100% scale.
    const cores = d.per_core?.length ? [h_flex().h(34).w_full().gap(2).items_end().mb(6)
      .children(d.per_core.map((v, i) => v_flex().id(`core-${i}`).flex_1().h_full().justify_end().rounded(2).bg(t.hover).overflow_hidden()
        .child(div().w_full().bg(tone(v)).h(Math.max(1, Math.round(34 * Math.min(100, v) / 100)))))),
      div().pb(4).text_size(10.5).text_color(t.dim).child(`Each core · busiest ${Math.round(Math.max(...d.per_core))}%`)] : [];

    const meters = [];
    if (d.cpu) meters.push(meter("cpu", "CPU", d.cpu.pct, `${d.cores} cores · load ${d.load?.toFixed(2) ?? "–"}`,
      [...cores, ...list("cpu", d.top_cpu ?? [], (p) => `${(p.cpu / (d.cores || 1)).toFixed(1)}%`, (p) => p.cpu / (100 * (d.cores || 1)))]));
    if (d.mem) meters.push(meter("mem", "Memory", d.mem.pct, `${bytes(d.mem.used)} of ${bytes(d.mem.total)}${d.swap?.used > (64 << 20) ? ` · swap ${bytes(d.swap.used)}` : ""}`,
      list("mem", d.top_mem ?? [], (p) => `${bytes(p.mem)} · ${(100 * p.mem / (d.mem?.total || 1)).toFixed(1)}%`, (p) => p.mem / (d.mem?.total || 1))));
    if (d.gpu) meters.push(meter("gpu", "GPU", d.gpu.pct, d.gpu.mem ? bytes(d.gpu.mem) : ""));
    if (d.disk) meters.push(meter("disk", "Disk", d.disk.pct, `${bytes(d.disk.total - d.disk.used)} free`));

    const battery = d.battery ? `${d.battery.pct}%${d.battery.state === "charging" ? " ⚡" : ""}` : null;
    return v_flex().id("machine-top").size_full().min_h(0).overflow_y_scrollbar().px(6).pt(6).pb(12).gap(2)
      .child(div().px(8).child(title(d.chip || "This Mac", battery ? `Battery ${battery}` : null)))
      .child(div().px(8).child(spark))
      .child(v_flex().pt(6).gap(2).children(meters));
  }
}
