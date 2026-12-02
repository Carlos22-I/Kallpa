/* Panel del establecimiento de salud: priorización, apoyo al diagnóstico (ADR-008), ruta de visitas y alertas. */
(async () => {
  const { api, toast, esc, edadTexto, createMap, HB_COLOR } = Kallpa;
  const $ = (id) => document.getElementById(id);
  const HB = { sin_dato: "Sin dosaje", sin_anemia: "Sin anemia", leve: "Anemia leve", moderada: "Anemia moderada", severa: "Anemia severa" };

  /* ---------- Sesión del panel (ADR-010) ----------
     El token solo viaja al ingresar y no se guarda. El navegador guarda una sesión firmada por el servidor, que la
     rechaza al cumplir su duración máxima. El cierre por inactividad lo controla esta página. Al cerrar la sesión se
     recarga la página, así no queda ningún dato de los niños en la pantalla ni en memoria. */
  const SKEY = "kallpa_sesion", AKEY = "kallpa_aviso";
  const store = {
    get(k) { try { return sessionStorage.getItem(k); } catch (_) { return null; } },
    set(k, v) { try { sessionStorage.setItem(k, v); } catch (_) { } },
    del(k) { try { sessionStorage.removeItem(k); } catch (_) { } },
  };
  store.del("kallpa_token");                                  // la versión anterior guardaba el token en el navegador
  let S = null;
  try { S = JSON.parse(store.get(SKEY)); } catch (_) { S = null; }
  const idleMs = () => S.inactividad_min * 60000;
  const minutos = (n) => `${n} ${n === 1 ? "minuto" : "minutos"}`;
  const motivoCierre = () => {
    if (!S) return "";
    if (Date.now() >= S.vence) return "Su sesión llegó a su duración máxima. Ingrese el token de nuevo.";
    if (Date.now() - S.actividad >= idleMs()) return `Se cerró la sesión tras ${minutos(S.inactividad_min)} sin actividad.`;
    return "";
  };
  function logout(aviso = "") {
    store.del(SKEY);
    if (aviso) store.set(AKEY, aviso);
    location.replace("/panel");
  }
  if (S && motivoCierre()) { store.set(AKEY, motivoCierre()); store.del(SKEY); S = null; }

  const papi = async (p, o = {}) => {
    try {
      return await api(`/api/panel${p}`, { ...o, headers: { "X-Panel-Session": S.sesion, "content-type": "application/json" } });
    } catch (err) {
      if (err.message === "Sesión vencida") logout("Su sesión llegó a su duración máxima. Ingrese el token de nuevo.");
      else if (err.message === "No autorizado") logout("La sesión ya no es válida (¿cambió el token?). Ingrese de nuevo.");
      throw err;
    }
  };

  function watchSession() {
    const hora = new Intl.DateTimeFormat("es-PE", { hour: "2-digit", minute: "2-digit" }).format(new Date(S.vence));
    $("sesion-info").textContent = `Sesión hasta las ${hora}`;
    $("sesion-info").hidden = false; $("logout").hidden = false;
    $("logout").onclick = (e) => { e.preventDefault(); logout("Sesión cerrada."); };
    let saved = 0;
    const touch = () => {
      S.actividad = Date.now();
      if (S.actividad - saved > 15000) { saved = S.actividad; store.set(SKEY, JSON.stringify(S)); }
    };
    ["pointerdown", "keydown", "wheel", "touchstart"].forEach((ev) => document.addEventListener(ev, touch, { passive: true }));
    const check = () => { const m = motivoCierre(); if (m) logout(m); };
    setInterval(check, 20000);
    document.addEventListener("visibilitychange", () => { if (!document.hidden) check(); });   // al volver de otra pestaña o de la suspensión
  }

  async function showLogin() {
    $("login").hidden = false;
    const aviso = store.get(AKEY);
    if (aviso) { $("login-aviso").textContent = aviso; $("login-aviso").hidden = false; store.del(AKEY); }
    try {
      const p = (await api("/api/config")).panel_sesion;
      $("l-horas").textContent = `${p.horas} ${p.horas === 1 ? "hora" : "horas"}`; $("l-min").textContent = minutos(p.inactividad_min);
    } catch (_) { /* se quedan los valores por defecto del texto */ }
    $("login-token").focus();
    $("login-form").onsubmit = async (e) => {
      e.preventDefault();
      const t = $("login-token").value.trim();
      $("login-err").textContent = "";
      try {
        const r = await api("/api/panel/sesion", { method: "POST", headers: { "X-Panel-Token": t } });
        // La duración se cuenta con el reloj del navegador; el servidor igual verifica la suya.
        S = { sesion: r.sesion, vence: Date.now() + r.duracion_s * 1000, inactividad_min: r.inactividad_min, actividad: Date.now() };
        store.set(SKEY, JSON.stringify(S));
        $("login-token").value = "";
        $("login").hidden = true;
        start();
      } catch (err) {
        $("login-err").textContent = err.message === "No autorizado" ? "Token incorrecto." : err.message;
      }
    };
  }

  if (S) start(); else showLogin();

  async function start() {
    $("app").hidden = false;
    watchSession();
    const cfg = await api("/api/config");
    $("f-sector").innerHTML = `<option value="">Todos los sectores</option>` + cfg.sectores.map((s) => `<option>${esc(s.nombre)}</option>`).join("");
    const map = createMap($("map"), cfg.centro, cfg.sectores);
    const ALT = Object.fromEntries(cfg.sectores.map((s) => [s.nombre, s.altitud_msnm]));
    const today = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Lima" }).format(new Date());   // AAAA-MM-DD en hora de Perú
    let rows = [], route = null;

    const spark = (arr) => `<span class="spark" title="Tendencia de adherencia (21 días)">${arr.map((v) => `<i style="height:${Math.max(2, v * 22)}px;opacity:${0.35 + v * 0.65}"></i>`).join("")}</span>`;

    function renderKids() {
      $("n-ninos").textContent = rows.length;
      $("ninos").innerHTML = rows.map((r, i) => {
        const n = r.nino;
        return `<div class="item" data-id="${n.id}">
          <div class="head"><b>#${i + 1} ${esc(n.alias)}</b><span class="muted">${edadTexto(r.edad_meses)} ·${esc(n.sector)}</span>
            <span class="pill hb-${n.estado_hb}">${esc(HB[n.estado_hb])}${n.hb_valor ? ` · ${n.hb_valor} g/dL` : ""}</span>
            <span class="score">${r.prioridad}</span></div>
          <ul>${r.razones.map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
          <div class="row muted" style="margin-top:6px;font-size:12.5px">
            Adherencia: <b>${r.adherencia_14d ?? "—"}${r.adherencia_14d != null ? "%" : ""}</b> ${r.tendencia_adherencia.length ? spark(r.tendencia_adherencia) : ""}
            · Dieta 7 d: <b>${r.puntaje_dieta_7d ?? "—"}</b> · Código: ${esc(n.codigo)}
          </div>
          <details class="edit hb" data-kid="${n.id}"><summary>Registrar dosaje de hemoglobina</summary>
            <div class="formgrid">
              <div><label>Hb observada (g/dL)</label><input type="number" step="0.1" min="3" max="20" data-h="hb_valor"></div>
              <div><label>Fecha del dosaje</label><input type="date" data-h="hb_fecha" value="${today}" max="${today}"></div>
              <div><label>Altura de residencia (m s. n. m.)</label><input type="number" step="1" min="0" max="5500" data-h="altitud_msnm" placeholder="${ALT[n.sector] ?? ""} (sector)"></div>
            </div>
            <p class="muted" style="margin:4px 0 0">La norma usa la altura donde vivió el niño los últimos 4 meses. Si es la del sector, deje la casilla vacía.</p>
            <div class="row" style="margin-top:8px"><button class="btn sec" data-suggest="${n.id}">Ver clasificación sugerida</button></div>
            <div class="hb-res"></div>
            <div class="hb-hist"></div>
          </details>
          <details class="edit"><summary>Suplemento y próximo control</summary>
            <div class="formgrid">
              <div><label>Próximo control</label><input type="date" data-f="proximo_control" value="${n.proximo_control ?? ""}"></div>
            </div>
            <label>Esquema de suplemento indicado</label><input type="text" data-f="esquema_suplemento" value="${esc(n.esquema_suplemento)}">
            <div class="row" style="margin-top:8px"><button class="btn" data-save="${n.id}">Guardar</button><span class="muted">El esquema lo indica el establecimiento; Kallpa no calcula dosis.</span></div>
          </details>
        </div>`;
      }).join("") || '<p class="muted">Sin niños registrados.</p>';
    }

    /* ---------- Apoyo al diagnóstico (ADR-008): sugerencia según la NTS 213, confirmada por el profesional ---------- */
    const hbBody = (box) => {
      const body = {};
      box.querySelectorAll("[data-h]").forEach((el) => {
        const v = el.value.trim();
        if (v !== "") body[el.dataset.h] = el.type === "number" ? +v : v;
      });
      return body;
    };
    const fmt = (x) => Number(x).toFixed(1);
    const lastPro = () => { try { return sessionStorage.getItem("kallpa_profesional") || ""; } catch (_) { return ""; } };

    function renderSuggestion(box, s) {
      const options = Object.entries(HB).filter(([k]) => k !== "sin_dato")
        .map(([k, v]) => `<option value="${k}" ${k === s.sugerencia ? "selected" : ""}>${v}</option>`).join("");
      box.querySelector(".hb-res").innerHTML = `<div class="${s.con_anemia ? "result warn" : "result"}">
        <div>Hb observada <b>${fmt(s.hb_observada)}</b> − ${fmt(s.ajuste_altitud)} por altura (${s.altitud_msnm.toLocaleString("es-PE")} m) = <b>Hb ajustada ${fmt(s.hb_ajustada)} g/dL</b></div>
        <div style="margin-top:4px">Clasificación sugerida según la NTS 213: <b>${esc(s.sugerencia_texto)}</b> <span class="muted">(${esc(s.grupo_edad)})</span></div>
        <details style="margin-top:4px"><summary class="muted">Regla aplicada</summary><div class="muted">${esc(s.regla)}</div></details>
        <div class="formgrid" style="margin-top:6px">
          <div><label>Clasificación final</label><select data-c="estado_final">${s.requiere_nivel ? '<option value="" selected>Elija el nivel…</option>' : ""}${options}</select></div>
          <div><label>Profesional que confirma</label><input type="text" data-c="profesional" maxlength="80" value="${esc(lastPro())}" placeholder="Nombre y cargo"></div>
        </div>
        <label>Motivo <span class="muted">(obligatorio si cambia la sugerencia)</span></label><input type="text" data-c="motivo" maxlength="300">
        <div class="row" style="margin-top:8px"><button class="btn" data-confirm>Confirmar y guardar</button>
          <span class="muted">${esc(s.aviso)}</span></div>
      </div>`;
    }

    /* E1-4: evolución de la Hb ajustada (una serie) con el umbral "sin anemia" de la Tabla 13 como referencia. */
    function hbChart(h) {
      const pts = h.slice(0, 8).reverse();                    // del más antiguo al más reciente
      if (pts.length < 2) return "";
      const W = 520, H = 150, L = 34, R = 92, T = 12, B = 24;
      const t = pts.map((p) => Date.parse(p.fecha)), t0 = Math.min(...t), t1 = Math.max(...t);
      const ys = pts.flatMap((p) => [p.hb_ajustada, p.umbral_sin_anemia ?? p.hb_ajustada]);
      const y0 = Math.floor(Math.min(...ys) - 0.5), y1 = Math.ceil(Math.max(...ys) + 0.5);
      const x = (v) => L + (t1 === t0 ? (W - L - R) / 2 : ((v - t0) / (t1 - t0)) * (W - L - R));
      const y = (v) => T + ((y1 - v) / (y1 - y0)) * (H - T - B);
      const ticks = [y0, Math.round((y0 + y1) / 2), y1];
      const grid = ticks.map((v) => `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="g"/><text x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join("");
      // Umbral como escalón: cambia de 10.5 a 11.0 g/dL cuando el niño cumple 24 meses.
      const thr = pts.filter((p) => p.umbral_sin_anemia != null);
      const step = thr.length ? thr.map((p, i) => {
        const px = x(Date.parse(p.fecha)), py = y(p.umbral_sin_anemia);
        return i ? `H${px} V${py}` : `M${L} ${py} H${px}`;
      }).join(" ") + ` H${W - R}` : "";
      const last = thr[thr.length - 1];
      const line = pts.map((p, i) => `${i ? "L" : "M"}${x(Date.parse(p.fecha))} ${y(p.hb_ajustada)}`).join(" ");
      const dots = pts.map((p) => {
        const cx = x(Date.parse(p.fecha)), cy = y(p.hb_ajustada);
        const tip = `${p.fecha} · Hb ajustada ${fmt(p.hb_ajustada)} g/dL · ${p.estado_final_texto}`;
        return `<g class="pt" data-tip="${esc(tip)}"><circle cx="${cx}" cy="${cy}" r="11" class="hit"/><circle cx="${cx}" cy="${cy}" r="4.5" class="dot"/></g>`;
      }).join("");
      const lastP = pts[pts.length - 1];
      return `<figure class="hb-chart"><figcaption>Evolución de la Hb ajustada (g/dL)</figcaption>
        <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Hemoglobina ajustada de ${pts.length} dosajes; el último ${fmt(lastP.hb_ajustada)} g/dL">
          ${grid}
          ${step ? `<path d="${step}" class="thr"/><text x="${W - R + 6}" y="${y(last.umbral_sin_anemia) + 4}" class="lbl">sin anemia ≥ ${fmt(last.umbral_sin_anemia)}</text>` : ""}
          <path d="${line}" class="ln"/>${dots}
          <text x="${x(Date.parse(lastP.fecha)) + 8}" y="${y(lastP.hb_ajustada) - 8}" class="val">${fmt(lastP.hb_ajustada)}</text>
          <text x="${L}" y="${H - 6}">${esc(pts[0].fecha)}</text><text x="${W - R}" y="${H - 6}" text-anchor="end">${esc(lastP.fecha)}</text>
        </svg><div class="tip" hidden></div></figure>`;
    }

    // Tooltip del gráfico: el área de toque (r = 11) es más grande que el punto.
    $("ninos").addEventListener("pointerover", (e) => {
      const g = e.target.closest(".hb-chart .pt"); if (!g) return;
      const fig = g.closest(".hb-chart"), tip = fig.querySelector(".tip"), r = g.getBoundingClientRect(), f = fig.getBoundingClientRect();
      tip.textContent = g.dataset.tip; tip.hidden = false;
      tip.style.left = `${Math.min(r.left - f.left, f.width - 220)}px`; tip.style.top = `${r.top - f.top - 34}px`;
    });
    $("ninos").addEventListener("pointerout", (e) => {
      const g = e.target.closest(".hb-chart .pt"); if (g) g.closest(".hb-chart").querySelector(".tip").hidden = true;
    });

    async function loadHistory(box) {
      try {
        const h = await papi(`/ninos/${box.dataset.kid}/hemoglobina`);
        box.querySelector(".hb-hist").innerHTML = h.length ? `${hbChart(h)}<div class="muted" style="margin-top:8px"><b>Dosajes registrados</b>${h.slice(0, 5).map((r) =>
          `<div>${esc(r.fecha)} · ${fmt(r.hb_observada)} → ${fmt(r.hb_ajustada)} g/dL · <b>${esc(r.estado_final_texto)}</b>${r.corregida ? ` (sugerida: ${esc(r.sugerencia_texto)}; motivo: ${esc(r.motivo)})` : ""} · ${esc(r.profesional)}</div>`).join("")}</div>` : "";
      } catch (err) { toast(err.message); }
    }

    // "toggle" no burbujea: se escucha en la fase de captura.
    $("ninos").addEventListener("toggle", (e) => {
      if (e.target.matches("details.hb") && e.target.open) loadHistory(e.target);
    }, true);

    // Si cambia el valor, la fecha o la altura, la sugerencia mostrada ya no corresponde.
    $("ninos").addEventListener("input", (e) => {
      const box = e.target.closest("details.hb");
      if (box && e.target.matches("[data-h]")) box.querySelector(".hb-res").innerHTML = "";
    });

    $("ninos").onclick = async (e) => {
      const sug = e.target.closest("[data-suggest]");
      if (sug) {
        const box = sug.closest("details.hb");
        try { renderSuggestion(box, await papi(`/ninos/${sug.dataset.suggest}/hemoglobina/sugerencia`, { method: "POST", body: JSON.stringify(hbBody(box)) })); }
        catch (err) { toast(err.message); }
        return;
      }
      const conf = e.target.closest("[data-confirm]");
      if (conf) {
        const box = conf.closest("details.hb"), body = hbBody(box);
        box.querySelectorAll("[data-c]").forEach((el) => { body[el.dataset.c] = el.value.trim(); });
        try {
          await papi(`/ninos/${box.dataset.kid}/hemoglobina`, { method: "POST", body: JSON.stringify(body) });
          try { sessionStorage.setItem("kallpa_profesional", body.profesional); } catch (_) { }
          toast("Dosaje registrado"); await refresh();
        } catch (err) { toast(err.message); }
        return;
      }
      const b = e.target.closest("[data-save]"); if (!b) return;
      const box = b.closest(".item"), body = {};
      // Un campo vacío se envía como null: así el personal puede borrar un dato mal registrado.
      box.querySelectorAll("[data-f]").forEach((el) => {
        const v = el.value.trim();
        body[el.dataset.f] = v === "" ? null : v;
      });
      try { await papi(`/ninos/${b.dataset.save}`, { method: "PATCH", body: JSON.stringify(body) }); toast("Guardado"); await refresh(); }
      catch (err) { toast(err.message); }
    };

    function drawMap() {
      map.clear();
      map.icon(cfg.establecimiento.lat, cfg.establecimiento.lng, "🏥", cfg.establecimiento.nombre);
      if (route) map.line([route.origen, ...route.paradas, route.origen], "#7a1f2b");
      for (const r of rows) {
        if (r.nino.lat == null) continue;
        map.circle(r.nino.lat, r.nino.lng, { color: HB_COLOR[r.nino.estado_hb], radius: 5 + r.prioridad / 12, label: `${r.nino.alias} · prioridad ${r.prioridad}` });
      }
      if (route) route.paradas.forEach((s) => map.number(s.lat, s.lng, s.orden));
    }

    $("ruta").onclick = async () => {
      try {
        route = await papi("/visitas", { method: "POST", body: JSON.stringify({ max_visitas: +$("max").value, sector: $("f-sector").value }) });
        $("ruta-res").innerHTML = `<div class="result"><b>${route.paradas.length} visitas · ${route.distancia_km} km a pie · ~${Math.round(route.duracion_min / 60 * 10) / 10} h (incluye 25 min por visita)</b>
          <div class="muted">Sin optimizar: ${route.distancia_sin_optimizar_km} km → <b>ahorro ${route.ahorro_pct}%</b> de recorrido. ${esc(route.algoritmo)}</div>
          <ol style="margin:6px 0 0;padding-left:20px;font-size:13.5px">${route.paradas.map((s) => `<li>${esc(s.alias)} (${esc(s.sector)}) · prioridad ${s.prioridad} · llega en ~${s.llegada_min} min</li>`).join("")}</ol></div>`;
        drawMap();
      } catch (err) { toast(err.message); }
    };

    async function refresh() {
      try {
        const sector = $("f-sector").value;
        const [d, r, al, ia] = await Promise.all([papi("/resumen"), papi(`/ninos${sector ? `?sector=${encodeURIComponent(sector)}` : ""}`), papi("/alertas"), papi("/ia")]);
        const cadena = ia.cadena.map((x) => `${esc(x.proveedor)} <span class="pill">${esc(x.circuito)}</span>`).join(" → ");
        const usos = Object.entries(ia.uso).map(([k, v]) => `<div>${esc(k)}: ${v.llamadas} llamadas (${v.errores} errores) · ${v.tokens_entrada + v.tokens_salida} tokens · US$ ${v.costo_usd.toFixed(4)} · ~US$ ${v.costo_promedio_por_llamada_usd.toFixed(5)} por llamada · ${v.latencia_promedio_s} s</div>`).join("");
        $("ia").innerHTML = `<div>Cadena: ${cadena}</div>${usos || "<div>Sin llamadas a IA externa desde el último reinicio.</div>"}<div><b>Costo total estimado: US$ ${ia.costo_total_usd.toFixed(4)}</b></div>`;
        rows = r;
        const k = [[d.ninos, "Niños en seguimiento"], [`${d.adherencia_promedio}%`, "Adherencia promedio al suplemento (14 d)"],
          [d.alta_prioridad, "Prioridad alta (≥ 60)"], [d.controles_vencidos, "Controles vencidos"],
          [`${d.platos_con_hierro_pct}%`, "Platos con hierro esta semana (≥ 60 pts)"], [d.comidas_semana, "Comidas registradas (7 d)"]];
        $("kpis").innerHTML = k.map(([v, l]) => `<div class="card kpi"><div class="v">${esc(v)}</div><div class="l">${esc(l)}</div></div>`).join("");
        const max = Math.max(1, ...d.riesgo_por_sector.map((s) => s.riesgo_promedio));
        $("sectores").innerHTML = d.riesgo_por_sector.map((s) => `<div class="bar"><span>${esc(s.sector)}</span><div class="track"><div class="fill" style="width:${(100 * s.riesgo_promedio) / max}%"></div></div><span>${s.riesgo_promedio}</span></div>`).join("");
        const icon = { severa: "🩸", molestia: "⚠️", sin_suplemento: "💊" };
        $("eventos").innerHTML = al.slice(0, 15).map((a) => `<div>${icon[a.tipo]} <b>${esc(a.alias)}</b> (${esc(a.sector)}) · ${esc(a.detalle)} · ${esc(a.fecha)}</div>`).join("") || "Sin alertas.";
        renderKids(); drawMap();
      } catch (err) { toast(err.message); }
    }
    $("f-sector").onchange = () => { route = null; $("ruta-res").innerHTML = ""; refresh(); };
    await refresh();
  }
})();
