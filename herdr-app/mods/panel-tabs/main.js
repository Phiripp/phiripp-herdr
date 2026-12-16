import { View, div } from "gpui-kit";
import { h_flex } from "gpui-base";
import { layout, theme, run, props } from "herdr";

// The tab strip of the right sidebar: one tab per child of the "panel-body" stack (or of
// props.stack, for a stack nested in one of its tabs: a quieter strip without the close button), so a mod
// added to that stack in the layout gets its tab here. A child's "title" in the layout names
// its tab; otherwise its id does.
function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) {
    const found = find(child, id);
    if (found) return found;
  }
  return null;
}

const label = (child) => child.title ?? child.id.replace(/[-_]/g, " ").replace(/^./, (c) => c.toUpperCase());

export default class PanelTabs extends View {
  render() {
    const t = theme(), stack = props()?.stack ?? "panel-body", nested = stack !== "panel-body", body = find(layout(), stack);
    const tab = (child) => {
      const on = body.active === child.id;
      return h_flex().id(`${stack}-tab-${child.id}`).h(nested ? 22 : 26).px(7).flex_none().items_center().rounded(6).text_size(nested ? 11.5 : 12)
        .bg(on && !nested ? t.selected : t.chrome).text_color(on ? (nested ? t.accent : t.foreground) : t.muted).hover((s) => s.bg(t.hover)).cursor_pointer()
        .on_click(() => run("layout.select", { stack, child: child.id })).child(label(child));
    };
    return h_flex().size_full().px(6).gap(1).items_center().border_b(1).border_color(t.border)
      .child(h_flex().id(`${stack}-tab-scroll`).flex_1().min_w(0).gap(1).items_center().overflow_x_scroll().children((body?.children ?? []).map(tab)))
      .when(!nested, (e) => e.child(div().id("panel-close").size(24).flex_none().flex().items_center().justify_center().rounded(6).text_size(15).text_color(t.dim)
        .hover((s) => s.bg(t.hover).text_color(t.foreground)).cursor_pointer()
        .on_click(() => run("layout.hide", { id: "panel" })).child("×")));
  }
}
