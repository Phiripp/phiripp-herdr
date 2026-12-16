import { View, div } from "gpui-kit";
import { v_flex, h_flex } from "gpui-base";
import { exec, appHome, layout, theme, window, checking, props, focused, run, home, notify } from "herdr";

// Two right-sidebar views over the gh CLI, picked by props.view:
//   "prs": your open pull requests everywhere, with their checks and review state. Clicking one
//          opens its links and each unresolved review comment; "Resolve with agent" opens a
//          Claude tab in the repository with that task.
//   "ci":  the latest workflow runs of the repository the focused terminal is in; "Fix" on a
//          failed run opens a Claude tab with that task.
// tools/github-panel.py does the reading, only while the view is on screen.
const EVERY = { prs: 120000, ci: 30000 };

function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

function ago(iso) {
  const m = Math.floor((Date.now() - Date.parse(iso)) / 60000);
  return m < 1 ? "now" : m < 60 ? `${m}m` : m < 1440 ? `${Math.floor(m / 60)}h` : `${Math.floor(m / 1440)}d`;
}

// thread: one review comment to address, or null for every unresolved one.
function resolveTask(pr, thread) {
  const where = `Pull request #${pr.number} in ${pr.repo} (${pr.url}), branch ${pr.branch}`;
  const clone = pr.folder ? "" : `This repository isn't cloned on this machine yet: clone it with gh into ~/Desktop first and work there. `;
  const rules = `Ask me before pushing, replying on GitHub or resolving threads.`;
  if (thread) {
    return `${where}, has this unresolved review comment by ${thread.author}${thread.path ? ` on ${thread.path}${thread.line ? `:${thread.line}` : ""}` : ""} (${thread.url}): "${thread.body}". `
      + clone + `Read the full thread with gh, check out the branch and address it in the code. Commit the fix, then tell me what you changed or why you disagree. ` + rules;
  }
  return `${where}, has ${pr.unresolved} unresolved review thread${pr.unresolved === 1 ? "" : "s"}. ` + clone
    + `Read every unresolved thread with gh (gh api graphql, reviewThreads), check out the branch, and address each comment in the code. `
    + `Commit the fixes, then give me a summary per thread of what you changed or why you disagree. ` + rules;
}

function fixTask(data, r) {
  return `The GitHub Actions run "${r.workflowName}" on branch ${r.headBranch} of ${data.repo} failed (${r.url}). `
    + `Read the failure with gh run view ${r.databaseId} --log-failed, find the cause and fix it in this repository. `
    + `Tell me what failed and what you changed. Ask me before pushing.`;
}

export default class GithubPanel extends View {
  init(_props, cx) {
    this.view = props()?.view === "ci" ? "ci" : "prs";
    this.data = null; this.busy = false; this.at = 0; this.key = null; this.open = null;
    this.read(cx);
    cx.timer.every(5000, (cx) => this.read(cx));
  }

  shown() {
    // props.path: the [stack, child] pairs that must all be selected for this view to be on screen.
    const w = window(), root = layout();
    if (w && !w.visible) return false;
    if (find(root, "panel")?.hidden) return false;
    return (props()?.path ?? []).every(([stack, child]) => find(root, stack)?.active === child);
  }

  read(cx, force = false) {
    if (checking() || this.busy || !this.shown()) return;
    const cwd = this.view === "ci" ? focused()?.cwd ?? null : null;
    const key = this.view === "ci" ? cwd : "prs";
    if (!force && key === this.key && Date.now() - this.at < EVERY[this.view]) return;
    if (this.view === "ci" && !cwd) { this.data = { repo: null }; this.key = key; cx.notify(); return; }
    this.busy = true; cx.notify();
    exec(`${appHome()}/tools/github-panel.py`, this.view === "ci" ? ["ci", cwd] : ["prs"], { timeout: 40000 })
      .then((r) => { this.data = JSON.parse(r.stdout); this.key = key; this.at = Date.now(); })
      .catch(() => { this.data = { error: "Couldn't run gh." }; this.at = Date.now(); this.key = key; })
      .then(() => { this.busy = false; cx.notify(); });
  }

  agent(name, folder, task) {
    run("tab.new", { name, folder: folder ?? focused()?.cwd ?? home(), argv: ["claude"], task, focus: true });
  }

  render(cx) {
    const t = theme(), d = this.data;
    // Follow the focused terminal to another repository without waiting for the timer.
    if (this.view === "ci" && (focused()?.cwd ?? null) !== this.key && !this.busy && this.key !== null) this.read(cx);
    const dot = (color) => div().size(7).flex_none().rounded_full().bg(color);
    const pill = (text, color) => div().flex_none().h(17).px(6).flex().items_center().rounded(5).border_1().border_color(color).text_size(10).text_color(color).child(text);
    const action = (id, label, onClick) => div().id(id).flex_none().h(22).px(8).flex().items_center().rounded(6).bg(t.selected).text_size(11).text_color(t.foreground)
      .hover((s) => s.bg(t.accent).text_color(t.accent_foreground)).cursor_pointer()
      .on_mouse_down("left", (_e, cx) => cx.stop_propagation()).on_click((e, cx) => { cx.stop_propagation(); onClick(e, cx); }).child(label);
    const header = (title, right) => h_flex().h(36).flex_none().pl(14).pr(8).gap(8).items_center().text_size(12)
      .child(div().flex_1().min_w(0).truncate().text_color(t.muted).child(title))
      .child(div().flex_none().text_size(10.5).text_color(t.dim).child(this.busy ? "reading…" : right ?? ""))
      .child(div().id(`gh-refresh-${this.view}`).size(24).flex_none().flex().items_center().justify_center().rounded(6).text_size(14).text_color(t.dim)
        .hover((s) => s.bg(t.hover).text_color(t.foreground)).cursor_pointer().on_click((_e, cx) => this.read(cx, true)).child("↻"));
    const empty = (text) => div().px(14).py(10).text_size(12).text_color(t.dim).child(text);
    const frame = (head, rows) => v_flex().id(`github-${this.view}`).size_full().min_h(0)
      .child(head).child(v_flex().id(`github-${this.view}-list`).flex_1().min_h(0).overflow_y_scrollbar().px(6).pb(10).gap(1).children(rows));

    if (!d) return frame(header(this.view === "ci" ? "CI" : "My pull requests"), [empty("Reading…")]);
    if (d.error) return frame(header(this.view === "ci" ? d.repo ?? "CI" : "My pull requests"), [empty(d.error)]);

    if (this.view === "ci") {
      if (!d.repo) return frame(header("CI"), [empty("The focused terminal isn't in a GitHub repository.")]);
      const color = (r) => r.status !== "completed" ? t.working : r.conclusion === "success" ? t.done
        : ["failure", "timed_out", "startup_failure"].includes(r.conclusion) ? t.blocked : t.idle;
      const word = (r) => r.status !== "completed" ? r.status.replace("_", " ") : r.conclusion;
      const rows = (d.runs ?? []).map((r) => {
        const failed = color(r) === t.blocked;
        return v_flex().id(`run-${r.databaseId}`).px(8).py(6).gap(3).rounded(8).hover((s) => s.bg(t.hover)).cursor_pointer()
          .on_click(() => exec("open", [r.url]).catch(() => {}))
          .child(h_flex().gap(7).items_center().text_size(12)
            .child(dot(color(r)))
            .child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(r.workflowName))
            .when(failed, (e) => e.child(action(`fix-${r.databaseId}`, "Fix with agent", () => this.agent(`fix ${r.workflowName}`, d.folder, fixTask(d, r)))))
            .child(div().flex_none().text_size(10.5).text_color(t.dim).child(ago(r.createdAt))))
          .child(div().pl(14).truncate().text_size(11).text_color(t.muted).child(r.displayTitle))
          .child(div().pl(14).truncate().text_size(10.5).text_color(r.headBranch === d.branch ? t.accent : t.dim).child(r.headBranch ?? ""));
      });
      return frame(header(d.repo, `${rows.length} runs`), rows.length ? rows : [empty("No workflow runs.")]);
    }

    const checks = { SUCCESS: [t.done, "checks pass"], FAILURE: [t.blocked, "checks fail"], ERROR: [t.blocked, "checks fail"], PENDING: [t.working, "checks running"], EXPECTED: [t.working, "checks running"] };
    const review = { APPROVED: ["approved", t.done], CHANGES_REQUESTED: ["changes", t.blocked], REVIEW_REQUIRED: ["review", t.dim] };
    const prs = d.prs ?? [], need = prs.filter((p) => p.unresolved).length;
    const open = (url) => exec("open", [url]).catch(() => {});
    const rows = prs.map((p) => {
      const key = `${p.repo}#${p.number}`, opened = this.open === key, c = checks[p.checks];
      const head = v_flex().id(`pr-${key}`).px(8).py(6).gap(4).rounded(8).when(!opened, (e) => e.hover((s) => s.bg(t.hover))).cursor_pointer()
        .on_click((_e, cx) => { this.open = opened ? null : key; cx.notify(); })
        .child(h_flex().gap(7).items_center().text_size(12)
          .child(dot(c ? c[0] : t.idle))
          .child(div().flex_1().min_w(0).truncate().text_color(t.foreground).child(p.title))
          .child(div().flex_none().text_size(10.5).text_color(t.dim).child(ago(p.updated))))
        .child(h_flex().pl(14).gap(6).items_center().text_size(10.5).text_color(t.dim)
          .child(div().flex_1().min_w(0).truncate().child(`${p.repo.split("/")[1]} #${p.number}${c ? ` · ${c[1]}` : ""}`))
          .when(p.draft, (e) => e.child(pill("draft", t.dim)))
          .when(Boolean(review[p.review]), (e) => e.child(pill(review[p.review]?.[0] ?? "", review[p.review]?.[1] ?? t.dim)))
          .when(p.unresolved > 0, (e) => e.child(pill(`${p.unresolved} unresolved`, t.ansi3))));
      if (!opened) return head;
      // Opened: the pull request's links, then each unresolved comment with its own actions.
      const thread = (n, i) => v_flex().id(`pr-${key}-thread-${i}`).gap(4).p(8).rounded(8).bg(t.hover)
        .child(h_flex().gap(6).items_center().text_size(10.5).text_color(t.dim)
          .child(div().flex_none().text_color(t.muted).child(n.author))
          .child(div().flex_1().min_w(0).truncate().child(n.path ? `${n.path.split("/").pop()}${n.line ? `:${n.line}` : ""}` : ""))
          .when(n.outdated, (e) => e.child(div().flex_none().child("outdated"))))
        .child(div().text_size(11.5).text_color(t.foreground).child(n.body))
        .child(h_flex().pt(2).gap(6)
          .child(action(`resolve-${key}-${i}`, "Resolve with agent", () => this.agent(`PR #${p.number} comment`, p.folder, resolveTask(p, n))))
          .when(Boolean(n.url), (e) => e.child(action(`thread-open-${key}-${i}`, "Open", () => open(n.url)))));
      return v_flex().id(`pr-open-${key}`).rounded(8).border_1().border_color(t.border)
        .child(head)
        .child(v_flex().px(8).pb(8).gap(8)
          .child(h_flex().gap(6).flex_wrap()
            .child(action(`open-${key}`, "Open on GitHub", () => open(p.url)))
            .child(action(`copy-${key}`, "Copy URL", (_e, cx) => { cx.write_to_clipboard(p.url); notify({ title: "PR link copied", level: "success", timeout: 1500 }); }))
            .when(p.unresolved > 1, (e) => e.child(action(`resolve-${key}`, `Resolve all ${p.unresolved} with agent`, () => this.agent(`PR #${p.number} comments`, p.folder, resolveTask(p, null))))))
          .when(!p.folder && p.unresolved > 0, (e) => e.child(div().text_size(10.5).text_color(t.dim).child("Not cloned on this Mac: the agent will clone it into ~/Desktop first.")))
          .when(p.unresolved === 0, (e) => e.child(div().text_size(11).text_color(t.dim).child("No unresolved comments.")))
          .children(p.threads.map(thread)));
    });
    return frame(header("My pull requests", need ? `${need} with comments` : `${prs.length} open`), rows.length ? rows : [empty("No open pull requests.")]);
  }
}
