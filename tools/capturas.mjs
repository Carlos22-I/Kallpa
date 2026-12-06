// Capturas de Kallpa con Edge headless vía CDP (sin dependencias: Node 22+ trae WebSocket).
// Uso: node capturas.mjs <URL base> <token del panel> <foto del plato> <carpeta de salida>
import { spawn } from "node:child_process";
import { writeFileSync, readFileSync, mkdirSync, existsSync } from "node:fs";
import { resolve, join } from "node:path";
import { tmpdir } from "node:os";

const [BASE, TOKEN, FOTO, OUT] = process.argv.slice(2);
if (!BASE || !TOKEN || !FOTO || !OUT) { console.error("Uso: node capturas.mjs <URL> <token> <foto> <salida>"); process.exit(2); }
// Sin este control, una ruta equivocada solo se nota al final como "Failed to fetch" en la captura del plato.
if (!existsSync(FOTO)) { console.error(`✘ No existe la foto del plato: ${resolve(FOTO)}
  Arrastra el archivo a la terminal para pegar su ruta exacta.`); process.exit(2); }
mkdirSync(OUT, { recursive: true });
const EDGE = process.env.EDGE || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe";
const PORT = 9333;
const profile = join(tmpdir(), `kallpa-edge-${Date.now()}`);
const edge = spawn(EDGE, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--no-first-run", "--hide-scrollbars", "--lang=es-PE", "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let ws, id = 0; const pending = new Map();
async function connect() {
  for (let i = 0; i < 40; i++) {
    try {
      const t = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = t.find((x) => x.type === "page");
      if (page) { ws = new WebSocket(page.webSocketDebuggerUrl); break; }
    } catch (_) { }
    await sleep(500);
  }
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)(d); pending.delete(d.id); } };
}
const send = (method, params = {}) => new Promise((r, j) => {
  const i = ++id; pending.set(i, (d) => d.error ? j(new Error(`${method}: ${d.error.message}`)) : r(d.result));
  ws.send(JSON.stringify({ id: i, method, params }));
});
const ev = async (expr) => {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(`${expr.slice(0, 80)}: ${r.exceptionDetails.exception?.description}`);
  return r.result.value;
};
async function waitFor(expr, ms = 30000, what = expr) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) { if (await ev(`!!(${expr})`)) return; await sleep(300); }
  throw new Error(`Tiempo agotado esperando: ${what}`);
}
async function viewport(w, h, mobile = false) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: mobile ? 2 : 1, mobile });
}
async function go(url) { await send("Page.navigate", { url }); await sleep(800); await waitFor(`document.readyState === "complete"`); }
async function shot(name, clipSel = null) {
  let clip;
  if (clipSel) {
    const b = await ev(`(() => { const r = document.querySelector(${JSON.stringify(clipSel)}).getBoundingClientRect();
      return { x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height }; })()`);
    clip = { ...b, scale: 1 };
  }
  const r = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: !!clip, ...(clip ? { clip } : {}) });
  writeFileSync(join(OUT, name), Buffer.from(r.data, "base64"));
  console.log("✔", name);
}
const tilesReady = `(() => { const t = [...document.querySelectorAll(".leaflet-tile")]; return t.length > 0 && t.every((i) => i.complete && i.naturalWidth > 0); })()`;

try {
  await connect();
  await send("Page.enable"); await send("Runtime.enable"); await send("DOM.enable");
  await send("Emulation.setTimezoneOverride", { timezoneId: "America/Lima" });
  const errors = [];
  ws.addEventListener("message", (m) => { const d = JSON.parse(m.data); if (d.method === "Runtime.exceptionThrown") errors.push(d.params.exceptionDetails.exception?.description); });

  // ---------- Panel de salud ----------
  await viewport(1440, 900);
  await go(`${BASE}/panel`);
  await waitFor(`!document.getElementById("login").hidden`, 15000, "pantalla de ingreso");
  await shot("05-ingreso-panel.png");
  await ev(`(() => { document.getElementById("login-token").value = ${JSON.stringify(TOKEN)};
    document.getElementById("login-form").requestSubmit(); })()`);
  await waitFor(`document.querySelectorAll("#ninos .kid").length > 0`, 30000, "lista de niños");
  await sleep(600);
  await shot("02-panel-salud.png");

  // Pestaña de la ruta: el mapa se crea al abrirla.
  await ev(`document.querySelector('#tabs [data-tab="ruta"]').click()`);
  await waitFor(tilesReady, 30000, "mosaicos del mapa");
  const tiles403 = await ev(`[...document.querySelectorAll(".leaflet-tile")].filter((i) => i.naturalWidth === 0).length`);
  await ev(`document.getElementById("ruta").click()`);
  await sleep(2500);
  await waitFor(tilesReady, 20000, "mosaicos tras la ruta");
  await sleep(800);
  await shot("06-ruta-visitas.png");
  await ev(`document.querySelector('#tabs [data-tab="priorizados"]').click()`);

  // Ficha del niño: primer niño de Tamburco (o el primero de la lista).
  await ev(`(() => { const k = [...document.querySelectorAll("#ninos .kid")];
    (k.find((b) => b.textContent.includes("Tamburco")) || k[0]).click(); })()`);
  await waitFor(`document.querySelector("#f-evolucion .stats")`, 15000, "evolución del niño");
  await sleep(600);
  await shot("07-ficha-evolucion.png", "#ficha");

  // Dosaje en la misma ficha: Hb 11.9.
  await ev(`(() => { document.querySelector('#f-tabs [data-tab="dosaje"]').click();
    document.querySelector('#f-dosaje [data-h="hb_valor"]').value = "11.9";
    document.querySelector("#f-dosaje [data-suggest]").click(); })()`);
  await waitFor(`document.querySelector("#f-dosaje .hb-res [data-confirm]")`, 15000, "clasificación sugerida");
  await ev(`(() => { document.querySelector("#f-dosaje .hb-res details").open = true;
    const n = document.querySelector('#f-dosaje [data-c="profesional"]'); if (n) n.value = "Enfermera de turno (demo)"; })()`);
  await sleep(600);
  await shot("04-clasificacion-hb.png", "#ficha");
  await ev(`document.getElementById("ficha").close()`);

  // ---------- App familiar (móvil) ----------
  await viewport(412, 915, true);
  await go(`${BASE}/?codigo=K-DEMO1`);
  await waitFor(`!document.getElementById("v-app").hidden`, 20000, "app familiar");
  await sleep(500);
  await shot("08-app-familia-inicio.png");
  await ev(`document.querySelector('#tabs [data-tab="suplemento"]').click()`);
  await sleep(400);
  await shot("09-app-familia-suplemento.png");
  await ev(`document.querySelector('#tabs [data-tab="foto"]').click()`);
  const { root } = await send("DOM.getDocument");
  const { nodeId } = await send("DOM.querySelector", { nodeId: root.nodeId, selector: "#foto" });
  await send("DOM.setFileInputFiles", { nodeId, files: [resolve(FOTO)] });
  await ev(`document.getElementById("foto").dispatchEvent(new Event("change"))`);
  await sleep(500);
  await ev(`document.getElementById("f-comida").requestSubmit()`);
  await waitFor(`document.getElementById("r-comida").textContent.trim().length > 0`, 60000, "resultado del plato");
  await sleep(800);
  await ev(`document.getElementById("r-comida").scrollIntoView({ block: "start" }); window.scrollBy(0, -12)`);
  await sleep(400);
  await shot("01-app-familia.png");
  const resultado = await ev(`document.getElementById("r-comida").innerText`);
  writeFileSync(join(OUT, "resultado-plato.txt"), resultado, "utf8");

  console.log(JSON.stringify({ mosaicos_fallidos: tiles403, errores_js: errors }, null, 1));
} catch (e) {
  console.error("✘", e.message);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch (_) { }
  edge.kill();
}
