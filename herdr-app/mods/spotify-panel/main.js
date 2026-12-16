import { View, div, svg, image } from "gpui-kit";
import { v_flex, h_flex, SliderState, Slider, SliderTrack, SliderIndicator, SliderThumb } from "gpui-base";
import { exec, appHome, layout, theme, window, checking } from "herdr";

// A player for the Spotify desktop app on this Mac, through tools/spotify.jxa (AppleScript):
// cover, title, a seek bar, previous / play / next, shuffle and repeat. It sits in its own card
// under the right sidebar and reads the player every two seconds only while that is on screen, and counts the seconds in between.
const GREEN = "#1ed760", POLL = 2000;
const ART = /^https:\/\/i\.scdn\.co\/image\/([a-f0-9]{40})$/i;

function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

const clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

export default class SpotifyPanel extends View {
  init(_props, cx) {
    this.player = null; this.busy = false; this.cover = null; this.coverFor = null;
    this.drag = { seek: null };
    this.seek = SliderState.new({ min: 0, max: 1000, step: 1, value: 0 });
    this.seek.on("change", (v, cx) => { this.drag.seek = Number(v); cx.notify(); });
    this.seek.on("release", (v, cx) => {
      const d = this.player?.track?.duration ?? 0;
      this.drag.seek = null;
      this.send(cx, "seek", (Number(v) / 1000) * d);
    });
    this.send(cx, "state");
    cx.timer.every(POLL, (cx) => this.send(cx, "state"));
    cx.timer.every(1000, (cx) => { if (this.player?.state === "playing" && this.shown()) cx.notify(); });
  }

  shown() {
    const w = window();
    if (w && !w.visible) return false;
    return !find(layout(), "panel")?.hidden;
  }

  // A poll gives way to a command; a command waits for nothing.
  send(cx, command, value) {
    if (checking()) return;
    if (command === "state" && (this.busy || !this.shown())) return;
    const token = (this.token = (this.token ?? 0) + 1);
    this.busy = true;
    const args = ["-l", "JavaScript", `${appHome()}/tools/spotify.jxa`, command];
    if (value !== undefined) args.push(String(value));
    exec("osascript", args, { timeout: 10000 }).then((r) => {
      if (token !== this.token) return;
      if (r.code !== 0) { this.error = /-1743|not authori[sz]ed/i.test(r.stderr) ? "denied" : "failed"; return; }
      this.error = null;
      this.player = JSON.parse(r.stdout);
      this.loadCover(cx, this.player.track?.art);
    }).catch(() => { if (token === this.token) this.error = "failed"; })
      .then(() => { if (token === this.token) this.busy = false; cx.notify(); });
  }

  loadCover(cx, url) {
    const m = ART.exec(url ?? "");
    if (!m) { this.cover = null; this.coverFor = null; return; }
    if (this.coverFor === m[1]) return;
    this.coverFor = m[1]; this.cover = null;
    const rel = `data/spotify-panel/art/${m[1]}.jpg`, file = `${appHome()}/${rel}`;
    // Fetch the cover once, and keep the twelve newest.
    exec("sh", ["-c", 'f="$1"; d=$(dirname "$f"); mkdir -p "$d"; [ -s "$f" ] || { curl -fsS --max-time 10 -o "$f.part" "$2" && mv "$f.part" "$f"; } && touch "$f" && ls -t "$d"/*.jpg | tail -n +13 | while read -r old; do rm -f "$old"; done',
      "cover", file, m[0]], { timeout: 15000 })
      .then((r) => { if (r.code === 0 && this.coverFor === m[1]) { this.cover = rel; cx.notify(); } }).catch(() => {});
  }

  render(cx) {
    const t = theme(), p = this.player;
    const note = (text, action, label) => v_flex().size_full().items_center().justify_center().gap(12).px(20).text_size(12).text_color(t.dim)
      .child(svg("mods/spotify-panel/music.svg").size(26)).child(div().text_center().child(text))
      .when(Boolean(action), (e) => e.child(div().id("spotify-open").h(28).px(12).flex().items_center().rounded(14).bg(GREEN).text_color("#06120a").font_semibold().cursor_pointer().on_click(action).child(label ?? "")));
    if (this.error === "denied") return note("Herdr isn't allowed to control Spotify. Allow it in System Settings › Privacy & Security › Automation.");
    if (!p) return note(this.error ? "Couldn't reach Spotify." : "Reading…");
    if (!p.running) return note("Spotify isn't open.", () => this.send(cx, "toggle"), "Open and play");
    const track = p.track;
    if (!track) return note("Nothing loaded in Spotify.", () => this.send(cx, "open"), "Show Spotify");

    const playing = p.state === "playing";
    const position = this.drag.seek != null ? (this.drag.seek / 1000) * track.duration
      : Math.min(track.duration, track.position + (playing ? (Date.now() - p.at) / 1000 : 0));
    if (this.drag.seek == null) this.seek.set_value(track.duration ? Math.round((1000 * position) / track.duration) : 0);
    // The song ran out between two readings: ask now instead of waiting for the next one.
    if (playing && position >= track.duration && !this.busy) this.send(cx, "state");

    const slider = (state, id) => Slider.new(state).w_full().child(
      SliderTrack.new(state).h(16).w_full().flex().items_center().cursor_pointer().child(
        SliderIndicator.new(state).relative().w_full().h(4).rounded(2).bg(t.hover)
          .range_style((fill) => fill.bg(GREEN).rounded(2))
          .child(SliderThumb.new(state).id(id).size(10).rounded(5).bg(t.foreground).ml(-5).mt(-3))));
    const button = (id, icon, size, action, on, tip) => div().id(`spotify-${id}`).size(34).flex_none().flex().items_center().justify_center().rounded(17)
      .text_color(on ? GREEN : t.muted).hover((s) => s.bg(t.hover).text_color(on ? GREEN : t.foreground)).cursor_pointer()
      .on_click(action).child(svg(`mods/spotify-panel/${icon}.svg`).size(size));

    const art = div().id("spotify-art").w_full().flex().justify_center().cursor_pointer().on_click(() => this.send(cx, "open"))
      .child(this.cover ? image(this.cover).size(200).rounded(10)
        : div().size(200).rounded(10).bg(t.hover).flex().items_center().justify_center().text_color(t.dim).child(svg("mods/spotify-panel/music.svg").size(40)));

    return v_flex().id("spotify-panel").size_full().min_h(0).overflow_y_scrollbar().px(16).pt(16).pb(10).gap(10)
      .child(art)
      .child(v_flex().gap(2).items_center()
        .child(div().w_full().text_center().truncate().text_size(14.5).font_semibold().text_color(t.foreground).child(track.title))
        .child(div().w_full().text_center().truncate().text_size(12).text_color(t.muted).child(track.artist))
        .child(div().w_full().text_center().truncate().text_size(11).text_color(t.dim).child(track.album)))
      .child(v_flex().gap(1)
        .child(slider(this.seek, "spotify-seek-thumb"))
        .child(h_flex().justify_between().text_size(10.5).text_color(t.dim).child(clock(position)).child(clock(track.duration))))
      .child(h_flex().justify_center().items_center().gap(6)
        .child(button("shuffle", "shuffle", 15, () => this.send(cx, "shuffle"), p.shuffle, p.shuffle ? "Shuffle is on" : "Shuffle"))
        .child(button("previous", "previous", 17, () => this.send(cx, "previous"), false, "Previous"))
        .child(div().id("spotify-toggle").size(42).flex_none().flex().items_center().justify_center().rounded(21).bg(GREEN).text_color("#06120a")
          .hover((s) => s.opacity(0.88)).cursor_pointer().on_click(() => this.send(cx, "toggle"))
          .child(svg(`mods/spotify-panel/${playing ? "pause" : "play"}.svg`).size(18)))
        .child(button("next", "next", 17, () => this.send(cx, "next"), false, "Next"))
        .child(button("repeat", "repeat", 15, () => this.send(cx, "repeat"), p.repeat, p.repeat ? "Repeat is on" : "Repeat")));
  }
}
