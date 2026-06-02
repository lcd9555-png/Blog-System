function collect_browser_metrics() {
  const navEntry = performance.getEntriesByType("navigation")[0];
  const legacyTiming = performance.timing;
  const domContentLoadedMs = navEntry
    ? Math.round(navEntry.domContentLoadedEventEnd)
    : legacyTiming.domContentLoadedEventEnd - legacyTiming.navigationStart;
  const loadEventMs = navEntry
    ? Math.round(navEntry.loadEventEnd)
    : legacyTiming.loadEventEnd - legacyTiming.navigationStart;

  const payload = {
    metric_name: "dom_content_loaded_ms",
    dom_content_loaded_ms: domContentLoadedMs,
    load_event_ms: loadEventMs,
    url: window.location.href,
    captured_at: new Date().toISOString(),
  };

  console.log("[browser-perf]", JSON.stringify(payload));
  return payload;
}
