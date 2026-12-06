// F1-4: prueba en lote de fotos de platos. Sube cada foto como comida de K-DEMO1 y arma una tabla Markdown.
// Uso: node prueba-fotos.mjs <URL base> <carpeta con fotos> [salida.md]
// Solo fotos de PLATOS, sin personas ni documentos: se envían al proveedor de IA configurado.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join, extname } from "node:path";

const [BASE, DIR, OUT = "resultados-fotos.md"] = process.argv.slice(2);
if (!BASE || !DIR) { console.error("Uso: node prueba-fotos.mjs <URL> <carpeta> [salida.md]"); process.exit(2); }
const MIME = { ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp" };
const files = readdirSync(DIR).filter((f) => MIME[extname(f).toLowerCase()]).sort();
const rows = [];
for (const f of files) {
  const fd = new FormData();
  fd.append("foto", new Blob([readFileSync(join(DIR, f))], { type: MIME[extname(f).toLowerCase()] }), f);
  const t0 = Date.now();
  const r = await fetch(`${BASE}/api/familias/K-DEMO1/comidas`, { method: "POST", body: fd });
  const s = ((Date.now() - t0) / 1000).toFixed(1);
  const m = await r.json();
  if (!r.ok) { rows.push(`| ${f} | ERROR ${r.status}: ${m.error ?? ""} | | | | | ${s} s | |`); console.log("✘", f, m.error); continue; }
  const foods = m.alimentos.map((a) => `${a.nombre} ${a.gramos} g`).join(", ") || "—";
  rows.push(`| ${f} | ${foods} | ${m.hierro_total_mg} | ${m.puntaje} | ${Math.round(m.confianza * 100)} % | ${m.estado} | ${s} s · ${m.proveedor} | ⬜ |`);
  console.log("✔", f, "→", foods);
}
const md = `| Foto | Alimentos detectados | Hierro (mg) | Puntaje | Confianza | Estado | Tiempo · proveedor | ¿Acertó? (anotar) |
|---|---|---|---|---|---|---|---|
${rows.join("\n")}
`;
writeFileSync(OUT, md, "utf8");
console.log(`\nTabla en ${OUT}`);
