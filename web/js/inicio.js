/* Portada: muestra si la IA está en línea y retoma el código familiar guardado. Sin dependencias. */
(async () => {
  let saved = null;
  try { saved = localStorage.getItem("kallpa_codigo"); } catch (_) { }
  if (saved) {
    const a = document.getElementById("cta-familia");
    a.textContent = "👪 Seguir como familia";
  }
  try {
    const r = await fetch("/api/health");
    const h = await r.json();
    const ext = (h.ia || []).find((p) => !String(p.proveedor).startsWith("local"));
    const el = document.getElementById("estado");
    el.textContent = ext && ext.circuito === "cerrado"
      ? `● Sistema en línea · IA: ${ext.proveedor.split(":").pop()} · base de datos: ${h.base_de_datos}`
      : `● Sistema en línea con el modelo local · base de datos: ${h.base_de_datos}`;
    el.hidden = false;
  } catch (_) { /* la portada funciona igual sin el estado */ }
})();
