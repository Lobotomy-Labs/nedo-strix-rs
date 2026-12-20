/* nedo dashboard page (/nedo): run info, parity, profile or bench and show the real nedo-cli output.
 * Plain IIFE using the Lobotomy Labs web dashboard SDK. Calls POST /api/plugins/nedo/run; every line of
 * output comes from the Rust `nedo-cli` binary.
 */
(function () {
  var SDK = window.__LOBOTOMY_PLUGIN_SDK__;
  if (!SDK || !window.__LOBOTOMY_PLUGINS__) return;
  var React = SDK.React;
  var useState = SDK.hooks.useState;
  var h = React.createElement;
  var API = "/api/plugins/nedo";

  var card = { background: "var(--card, #1a1726)", border: "1px solid var(--border, #302b44)", borderRadius: 10, padding: 14, marginBottom: 12 };
  var btn = { padding: "6px 12px", borderRadius: 7, border: "1px solid var(--border, #4a4366)", background: "var(--primary, #6d4fd6)", color: "#fff", cursor: "pointer", fontSize: 13 };
  var input = { padding: "6px 8px", borderRadius: 7, border: "1px solid var(--border, #4a4366)", background: "transparent", color: "inherit", fontSize: 13 };
  var mono = { fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace", fontSize: 12, whiteSpace: "pre-wrap", wordBreak: "break-word" };
  var COMMANDS = ["info", "parity", "profile", "bench"];

  function run(command, steps) {
    return fetch(API + "/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command: command, steps: command === "bench" ? Number(steps) || 30 : undefined })
    }).then(function (r) {
      return r.json().then(function (body) {
        if (!r.ok) throw new Error((body && body.error ? body.error : "HTTP " + r.status) + (body && body.hint ? "\n" + body.hint : ""));
        return body;
      });
    });
  }

  function NedoPage() {
    var _s = useState("30"), steps = _s[0], setSteps = _s[1];
    var _o = useState(""), out = _o[0], setOut = _o[1];
    var _e = useState(""), err = _e[0], setErr = _e[1];
    var _b = useState(""), busy = _b[0], setBusy = _b[1];

    function go(command) {
      setBusy(command); setErr(""); setOut("");
      run(command, steps)
        .then(function (d) { setOut(d.output || ""); })
        .catch(function (e) { setErr(String((e && e.message) || e)); })
        .then(function () { setBusy(""); });
    }

    return h("div", { style: { padding: 18, maxWidth: 1100, margin: "0 auto", color: "inherit" } },
      h("div", { style: { display: "flex", alignItems: "center", gap: 12, marginBottom: 14 } },
        h("h1", { style: { fontSize: 22, fontWeight: 600, margin: 0 } }, "NeDO"),
        h("span", { style: { opacity: 0.7, fontSize: 13 } }, "GPU cloth and soft-body solver on this machine's Vulkan GPU")
      ),
      err ? h("div", { style: Object.assign({}, card, { borderColor: "#7f1d1d", color: "#fca5a5" }) }, h("pre", { style: mono }, err)) : null,
      h("div", { style: card },
        h("div", { style: { display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" } },
          COMMANDS.map(function (c) {
            return h("button", { key: c, style: btn, disabled: !!busy, onClick: function () { go(c); } }, busy === c ? c + "…" : c);
          }),
          h("span", { style: { flex: 1 } }),
          h("span", { style: { fontSize: 13, opacity: 0.7 } }, "bench steps"),
          h("input", { style: Object.assign({}, input, { width: 70 }), value: steps, onChange: function (ev) { setSteps(ev.target.value); } })
        ),
        h("div", { style: { fontSize: 12, opacity: 0.65, marginTop: 8 } }, "bench takes a few minutes; parity must print PARITY PASS.")
      ),
      out ? h("div", { style: card }, h("pre", { style: mono }, out)) : null
    );
  }

  window.__LOBOTOMY_PLUGINS__.register("nedo", NedoPage);
})();
