export const STUCK_AFTER = 20 * 60 * 1000;

export function buildQueue(list, elapsed) {
  const longestFirst = (xs) => xs.sort((x, y) => elapsed(y) - elapsed(x));
  const waiting = longestFirst(list.filter((a) => a.status === "blocked"));
  const stuck = longestFirst(list.filter((a) => a.status === "working" && elapsed(a) >= STUCK_AFTER));
  const finished = longestFirst(list.filter((a) => a.status === "done"));
  return { waiting, stuck, finished, next: [...waiting, ...stuck, ...finished][0] ?? null };
}

// The next agent for cmd-i: the first in queue order not yet shown in this run of presses.
// Once every one has been, the run starts over from the top.
export function pickNext(order, current, shown) {
  const fresh = order.find((a) => a.address !== current && !shown.has(a.address));
  if (fresh) return { next: fresh, fresh: true };
  return { next: order.find((a) => a.address !== current) ?? null, fresh: false };
}
