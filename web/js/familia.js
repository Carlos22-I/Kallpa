/* App familiar: ingreso por código, registro de comidas y suplemento, recetas y asistente. */
(async () => {
  const { api, toast, esc, edadTexto } = Kallpa;
  const { t } = I18n;
  const $ = (id) => document.getElementById(id);
  // Un idioma a la vez: lo fijo se traduce aquí y lo que manda el servidor (consejos, recetas) viene con ?idioma=qu.
  I18n.apply(); I18n.toggle($("idioma"));
  const idioma = I18n.lang === "qu" ? "?idioma=qu" : "";
  const cfg = await api("/api/config");
  $("n-sector").innerHTML = cfg.sectores.map((s) => `<option>${esc(s.nombre)}</option>`).join("");
  // Solo menores de 5 años: el rango se calcula con la fecha de hoy, así se actualiza solo cada día.
  const isoLocal = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const hoy = new Date();
  $("n-nac").max = isoLocal(hoy);
  const limiteEdad = new Date(hoy);
  limiteEdad.setFullYear(limiteEdad.getFullYear() - 5);
  if (limiteEdad.getMonth() !== hoy.getMonth()) limiteEdad.setDate(0);
  limiteEdad.setDate(limiteEdad.getDate() + 1);
  $("n-nac").min = isoLocal(limiteEdad);
  let code = null, file = null, data = null, tabsReady = false;
  try { code = localStorage.getItem("kallpa_codigo"); } catch (_) { }
  const qs = new URLSearchParams(location.search).get("codigo");
  if (qs) code = qs.toUpperCase();

  /* ---------- ingreso ---------- */
  const tab = (nuevo) => {
    $("f-nuevo").hidden = !nuevo; $("f-codigo").hidden = nuevo;
    $("t-nuevo").className = nuevo ? "btn" : "btn sec"; $("t-codigo").className = nuevo ? "btn sec" : "btn";
  };
  $("t-codigo").onclick = () => tab(false);
  $("t-nuevo").onclick = () => tab(true);
  $("f-codigo").onsubmit = async (e) => { e.preventDefault(); await enter($("codigo").value.trim().toUpperCase()); };
  $("f-nuevo").onsubmit = async (e) => {
    e.preventDefault();
    try {
      const r = await api("/api/familias", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ alias: $("n-alias").value, nacimiento: $("n-nac").value, sector: $("n-sector").value,
          cuidador: $("n-cuid").value, consentimiento: $("n-ok").checked }),
      });
      await enter(r.codigo);
      showCode(r.codigo, r.alias);
    } catch (err) { toast(err.message); }
  };

  /* El código se muestra en un diálogo que no desaparece solo: antes era un aviso de 2.6 s y se perdía. */
  function showCode(c, alias) {
    const d = $("d-codigo");
    $("d-code").textContent = c; $("d-alias").textContent = alias;
    $("d-ok").checked = false; $("d-seguir").disabled = true;
    if (typeof d.showModal === "function") d.showModal();
    else { d.setAttribute("open", ""); }
  }
  $("d-ok").onchange = () => { $("d-seguir").disabled = !$("d-ok").checked; };
  $("d-seguir").onclick = () => { const d = $("d-codigo"); if (d.close) d.close(); else d.removeAttribute("open"); };
  // Esc no lo cierra hasta que la familia confirme que lo anotó.
  $("d-codigo").addEventListener("cancel", (e) => { if (!$("d-ok").checked) e.preventDefault(); });
  $("d-copiar").onclick = async () => {
    const c = $("d-code").textContent;
    try {
      await navigator.clipboard.writeText(c);
      toast(t("cod.copiado", "Código copiado"));
    } catch (_) {
      // Sin permiso de portapapeles (http o navegador antiguo): se selecciona para copiar a mano.
      const range = document.createRange(); range.selectNodeContents($("d-code"));
      const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
      toast(t("cod.manual", "Mantén presionado el código para copiarlo"));
    }
    $("d-ok").checked = true; $("d-seguir").disabled = false;
  };
  $("salir").onclick = (e) => { e.preventDefault(); try { localStorage.removeItem("kallpa_codigo"); } catch (_) { } location.href = "/familia"; };

  async function enter(c) {
    try {
      data = await api(`/api/familias/${encodeURIComponent(c)}${idioma}`);
      code = c;
      try { localStorage.setItem("kallpa_codigo", c); } catch (_) { }
      $("v-login").hidden = true; $("v-app").hidden = false; $("salir").hidden = false;
      render();
      if (!tabsReady) { Kallpa.tabs($("tabs"), { hash: true }); tabsReady = true; }
    } catch (err) { toast(err.message); }
  }

  /* ---------- render ---------- */
  function render() {
    const n = data.nino;
    const pct = data.referencia_hierro_mg ? Math.min(100, Math.round((100 * data.hierro_hoy_mg) / data.referencia_hierro_mg)) : 0;
    const hb = `<span class="pill hb-${n.estado_hb}">${esc(n.estado_hb_texto)}</span>`;
    // Franja siempre visible: lo esencial de hoy, y cada dato lleva a su pestaña.
    $("kpis").innerHTML = `
      <div class="who"><b>${esc(n.alias)}</b><span>${edadTexto(data.edad_meses)}</span></div>
      <a class="chip-st ${pct >= 100 ? "ok" : ""}" href="#foto">🍽️ <b>${data.hierro_hoy_mg}</b>/${data.referencia_hierro_mg} mg ${t("kpi.hoy", "hoy")}</a>
      <a class="chip-st ${data.suplemento_hoy ? "ok" : "pend"}" href="#suplemento">💊 ${data.suplemento_hoy ? t("kpi.sup_ok", "Hoy ✅") : t("kpi.sup_falta", "Falta hoy")}</a>`;
    $("resumen").innerHTML = `<div class="perfil">
        <div><h2 class="pane-h" style="margin:0">👶 ${esc(n.alias)}</h2><div class="muted">${edadTexto(data.edad_meses)} · ${esc(n.sector)} · ${t("nino.codigo", "código")} <b>${esc(n.codigo)}</b></div></div>
        <div>${hb}</div></div>
      <div class="stats">
        <div class="stat"><b>${data.hierro_hoy_mg} / ${data.referencia_hierro_mg} mg</b><span>${t("nino.hierro", "Hierro de las comidas hoy")}</span><div class="gauge"><span style="width:${pct}%"></span></div></div>
        <div class="stat ${data.adherencia_14d < 50 ? "bad" : ""}"><b>${data.adherencia_14d}%</b><span>${t("nino.adherencia", "Días con suplemento (14 días)")}</span></div>
        <div class="stat ${data.control_vencido ? "bad" : ""}"><b>${n.proximo_control ? esc(n.proximo_control) : "—"}</b><span>${data.control_vencido ? t("nino.vencido", "Control vencido: acude al establecimiento") : t("nino.control", "Próximo control")}</span></div>
      </div>`;
    $("sup-hoy").innerHTML = data.suplemento_hoy ? `<div class="result">${t("sup.ya", "✅ Hoy ya registraste que le diste el suplemento. ¡Bien!")}</div>`
      : `<div class="result warn">${t("sup.falta", "⏰ Todavía no registras el suplemento de hoy.")}</div>`;
    $("esquema").innerHTML = n.esquema_suplemento ? `${t("sup.esquema", "Indicación registrada:")} <b>${esc(n.esquema_suplemento)}</b>`
      : t("sup.sin_esquema", "El establecimiento aún no registró un esquema. Si te dieron suplemento, igual puedes marcarlo.");
    const max = Math.max(data.referencia_hierro_mg || 7, ...data.semana.map((d) => d.hierro_mg));
    $("week").innerHTML = data.semana.map((d) => {
      const dia = new Date(d.dia + "T12:00:00").toLocaleDateString("es-PE", { weekday: "short" });
      return `<div class="col"><span>${d.hierro_mg}</span><div class="b" style="height:${(70 * d.hierro_mg) / max}%"></div><span>${dia}</span><span class="pill-s">${d.suplemento ? "💊" : "·"}</span></div>`;
    }).join("");
    $("recetas").innerHTML = data.recetas.map((r) => `
      <div class="recipe"><b>${esc(r.nombre)}</b> <span class="pill">~${r.hierro_mg} mg ${I18n.lang === "qu" ? "hierro" : "de hierro"}</span> <span class="pill sev-1">${I18n.lang === "qu" ? `${r.edad_min_meses} ${t("recetas.desde")}` : `desde ${r.edad_min_meses} meses`}</span>
        ${r.motivo ? `<div class="why" style="margin:4px 0;font-size:14px">💡 ${esc(r.motivo)}</div>` : ""}
        <div class="muted" style="margin:4px 0">${esc(r.ingredientes_nombres.join(", "))}${r.acompanar_nombre ? ` · ${t("recetas.acompana", "acompaña con")} ${esc(r.acompanar_nombre.toLowerCase())}` : ""}</div>
        <div style="font-size:14px">${esc(r.pasos)}</div></div>`).join("") || `<p class="muted">${t("recetas.ninguna", "Sin recetas para esta edad.")}</p>`;
  }

  function mealCard(m) {
    const cls = m.estado === "revisar" ? "warn" : m.estado === "descartada_privacidad" ? "err" : "";
    const status = { registrada: "", revisar: t("plato.revisar", "⚠️ La IA no está muy segura: revisa que los alimentos sean correctos."),
      descartada_privacidad: t("plato.privacidad", "🔒 En la foto aparecía una persona: la foto no se guardó. Toma la foto solo del plato.") }[m.estado];
    // Las razones del puntaje son técnicas (mg, absorción) y quedan en castellano: en quechua van plegadas.
    const razones = `<ul class="muted" style="padding-left:18px">${m.razones.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`;
    return `<div class="result ${cls}">
      <div class="row"><span class="score-badge" style="color:${m.puntaje >= 70 ? "#2e7d32" : m.puntaje >= 40 ? "#8a6100" : "#b3261e"}">${m.puntaje}/100</span>
        <div><b>${esc(m.veredicto || "Plato con hierro")}</b><div class="muted">~${m.hierro_total_mg} mg de hierro (${m.hierro_hemo_mg} mg de origen animal)</div></div></div>
      ${status ? `<p><b>${status}</b></p>` : ""}
      <div style="margin-top:8px">${m.alimentos.map((a) => `<div class="food"><span>${a.origen_animal ? "🥩" : "🌿"} ${esc(a.nombre)} · ${a.gramos} g</span><b>${a.hierro_mg} mg</b></div>`).join("") || `<span class="muted">${t("plato.ninguno", "No se reconocieron alimentos.")}</span>`}</div>
      ${I18n.lang === "qu" ? `<details class="info"><summary>${t("plato.porque")}</summary>${razones}</details>` : razones}
      ${m.puntaje >= 90 ? `<b>${t("plato.excelente", "¡Excelente plato! 💪")}</b>` : ""}
      ${m.consejos.length ? `<b>${m.puntaje >= 90 ? t("plato.mas", "Un consejo más:") : t("plato.mejorar", "Para mejorar:")}</b><ul style="padding-left:18px;margin:4px 0">${m.consejos.map((t) => `<li>${esc(t)}</li>`).join("")}</ul>` : ""}
      <div class="muted" style="margin-top:6px">Confianza de la IA: ${Math.round(m.confianza * 100)}% · ${esc(m.proveedor)}</div>
      <div class="conf-bar"><span style="width:${Math.round(m.confianza * 100)}%"></span></div>
    </div>`;
  }

  /* ---------- comida ---------- */
  const showSend = () => { $("b-comida").hidden = !file && $("desc-box").hidden; };
  function setFile(f) {
    file = f || null;
    if (!file) return;
    $("preview").src = URL.createObjectURL(file); $("preview").hidden = false;
    $("drop").classList.add("has-photo");
    $("drop-txt").textContent = t("foto.cambiar", "📷 Cambiar foto"); $("drop-sub").hidden = true;
    showSend(); $("b-comida").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function resetPhoto() {
    file = null; $("preview").hidden = true; $("drop").classList.remove("has-photo");
    $("drop-txt").textContent = t("foto.btn", "Tomar foto del plato"); $("drop-sub").hidden = false;
    $("desc-box").hidden = true; showSend();
  }
  $("drop").onclick = () => $("foto").click();
  $("galeria").onclick = () => $("foto-galeria").click();
  $("escribir").onclick = () => { $("desc-box").hidden = false; showSend(); $("desc").focus(); };
  $("foto").onchange = () => setFile($("foto").files[0]);
  $("foto-galeria").onchange = () => setFile($("foto-galeria").files[0]);
  async function compress(f) {
    try {
      const bmp = await createImageBitmap(f);
      const s = Math.min(1, 1024 / Math.max(bmp.width, bmp.height));
      const cv = document.createElement("canvas"); cv.width = bmp.width * s; cv.height = bmp.height * s;
      cv.getContext("2d").drawImage(bmp, 0, 0, cv.width, cv.height);
      return await new Promise((r) => cv.toBlob((b) => r(new File([b], "plato.jpg", { type: "image/jpeg" })), "image/jpeg", 0.8));
    } catch (_) { return f; }
  }
  $("f-comida").onsubmit = async (e) => {
    e.preventDefault();
    if (!file && !$("desc").value.trim()) return toast(t("foto.falta", "Toma una foto o describe la comida."));
    const fd = new FormData();
    fd.append("descripcion", $("desc").value);
    if (file) fd.append("foto", await compress(file));
    $("b-comida").hidden = false; $("b-comida").disabled = true; $("b-comida").textContent = t("foto.analizando", "⏳ Analizando con IA…");
    try {
      const m = await api(`/api/familias/${code}/comidas${idioma}`, { method: "POST", body: fd });
      $("r-comida").innerHTML = mealCard(m);
      $("f-comida").reset(); resetPhoto();
      $("r-comida").scrollIntoView({ behavior: "smooth", block: "start" });
      data = await api(`/api/familias/${code}${idioma}`); render();
    } catch (err) { $("r-comida").innerHTML = `<div class="result err">${esc(err.message)}</div>`; }
    $("b-comida").disabled = false; $("b-comida").textContent = t("foto.calcular", "🔍 Calcular hierro"); showSend();
  };

  /* ---------- suplemento ---------- */
  async function sup(dado) {
    try {
      const r = await api(`/api/familias/${code}/suplemento`, { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ dado, nota: $("sup-nota").value }) });
      toast(r.molestia_reportada ? t("sup.molestia", "Registrado. Avisamos al personal de salud sobre la molestia.")
        : dado ? t("sup.ok", "¡Bien! Registrado 💪") : t("sup.no_ok", "Registrado. Mañana no lo olvides."));
      $("sup-nota").value = "";
      data = await api(`/api/familias/${code}${idioma}`); render();
    } catch (err) { toast(err.message); }
  }
  $("sup-si").onclick = () => sup(true);
  $("sup-no").onclick = () => sup(false);

  /* ---------- asistente ---------- */
  $("f-chat").onsubmit = async (e) => {
    e.preventDefault();
    const q = $("preg").value.trim(); if (!q) return;
    const send = $("f-chat").querySelector("button");
    $("chat").insertAdjacentHTML("beforeend", `<div class="msg yo">${esc(q)}</div>`); $("preg").value = "";
    // Indicador mientras responde la IA (puede tardar varios segundos con señal débil)
    const typing = document.createElement("div");
    typing.className = "msg bot typing"; typing.setAttribute("role", "status");
    typing.innerHTML = t("chat.pensando", "Kallpa está pensando") + '<span class="dots"><i></i><i></i><i></i></span>';
    $("chat").appendChild(typing); $("chat").scrollTop = $("chat").scrollHeight;
    $("preg").disabled = true; send.disabled = true; send.textContent = t("chat.esperando", "Esperando…");
    try {
      const r = await api("/api/asistente", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ pregunta: q, codigo: code }) });
      typing.outerHTML = `<div class="msg bot">${esc(r.respuesta)}<span class="prov">${esc(r.proveedor)}</span></div>`;
    } catch (err) { typing.outerHTML = `<div class="msg bot">${esc(err.message)}</div>`; }
    $("preg").disabled = false; send.disabled = false; send.textContent = t("chat.enviar", "Enviar"); $("preg").focus();
    $("chat").scrollTop = $("chat").scrollHeight;
  };

  // Preguntas sugeridas: un toque y se envía.
  $("sugeridas").onclick = (e) => {
    const c = e.target.closest(".chip"); if (!c) return;
    $("preg").value = c.textContent; $("f-chat").requestSubmit();
  };

  /* ---------- eliminar mis datos (ADR-009) ---------- */
  $("f-borrar").onsubmit = async (e) => {
    e.preventDefault();
    const conf = $("borrar-codigo").value.trim().toUpperCase();
    if (conf !== code) { toast(t("borrar.no_coincide", "El código no coincide.")); return; }
    if (!confirm(t("borrar.confirmar", "¿Seguro? Se borrarán todos los datos de tu niño o niña y no se pueden recuperar."))) return;
    try {
      await api(`/api/familias/${encodeURIComponent(code)}`, {
        method: "DELETE", headers: { "content-type": "application/json" }, body: JSON.stringify({ confirmacion: conf }),
      });
      try { localStorage.removeItem("kallpa_codigo"); } catch (_) { }
      alert(t("borrar.listo", "Tus datos fueron eliminados."));
      location.href = "/";
    } catch (err) { toast(err.message); }
  };

  if (code) await enter(code);
  else $("demo-hint").textContent = t("demo", "Demo: usa el código K-DEMO1 o regístrate.");
})();
