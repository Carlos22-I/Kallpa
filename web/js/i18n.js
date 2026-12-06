/* Idioma de la app familiar: castellano o runasimi (quechua chanka), uno a la vez, nunca lado a lado.
   - Los textos en castellano están en el HTML; los elementos con data-i18n="clave" se cambian por QU[clave].
     data-i18n-ph cambia el placeholder y data-i18n-aria el aria-label.
   - En JS: t("clave", "texto en castellano") devuelve el quechua si existe y, si no, el castellano.
   - Lo técnico y médico NO se traduce (hemoglobina/anemia, esquema y dosis del suplemento, razones del
     puntaje, confianza de la IA): esos elementos no llevan data-i18n.
   - Cambiar de idioma recarga la página: así todo (incluido lo que manda el servidor) sale en un solo idioma.
   BORRADOR POR VALIDAR con un hablante nativo de Apurímac (docs/ia-responsable.md §4.1). */
const I18n = (() => {
  const KEY = "kallpa_idioma";
  let lang = "es";
  try { lang = localStorage.getItem(KEY) === "qu" ? "qu" : "es"; } catch (_) { }

  const QU = {
    "brand.sub": "Wawanchikpa kallpan",
    "nav.salir": "Huk código",
    "lang.btn": "Castellano",
    "lang.aria": "Kastilla simipi qaway",
    // Ingreso
    "login.h": "Anemiata kuskalla harkasun",
    "login.p": "Apurímacpiqa 6 – 35 killayuq wawakunamanta kuskanmanta aswanmi anemiayuq. Platopa fotonwan Kallpaqa yupan hayka hierrota wawayki mikun, suplementonta yuyarichisunki, llaqtanchikpa mikunankunawan recetakunatapas qawachisunki. <b>5 watamanta uchuy wawakunapaq.</b>",
    "login.tengo": "Códigoyuqmi kani",
    "login.nuevo": "Qillqakuy",
    "login.codigo": "Código familiar (establecimiento de salud qusunki)",
    "login.entrar": "Yaykuy",
    "reg.alias": "Wawapa sutichan (alias)",
    "reg.nac": "Paqarisqan punchaw (5 watamanta uchuy)",
    "reg.sector": "Sector",
    "reg.cuid": "Qampa sutichayki",
    "reg.cuid.ph": "Ej.: Killapa maman",
    "reg.ok": "Kallpaqa wawaykipa mikusqankunata, suplemento qusqaykitapas waqaychanqa, establecimiento de salud yanapasunaykipaq. Manam DNI-ta, nitaq hunt'a sutiykitapas mañakunchu. Datoykikunata pichanankupaq mañakuyta atinki.",
    "reg.crear": "Códigoyta ruway",
    "demo": "Demo: K-DEMO1 códigota churay utaq qillqakuy.",
    // Pestañas
    "tabs.aria": "Rakikuna",
    "tab.foto": "Platopa fotón",
    "tab.suplemento": "Suplemento",
    "tab.nino": "Wawáy",
    "tab.recetas": "Recetakuna",
    "tab.preguntar": "Tapuy",
    // Foto del plato
    "foto.btn": "Platopa fotonta hurquy",
    "foto.sub": "Platollata, mana runayuqta. IA-m yupanqa hayka hierroyuq kasqanta.",
    "foto.cambiar": "📷 Fotota tikray",
    "foto.galeria": "🖼️ Galeríamanta akllay",
    "foto.escribir": "✍️ Mikunata qillqay",
    "foto.que": "¿Imatam mikurqa? <span class=\"muted\">(runasimipi utaq kastilla simipi)</span>",
    "foto.desc.ph": "Ej.: huk tortilla runtu yawarwan, naranjawan",
    "foto.calcular": "🔍 Hierrota yupay",
    "foto.analizando": "⏳ IA qawachkan…",
    "foto.falta": "Fotota hurquy utaq mikunata qillqay.",
    // Resultado del plato
    "plato.revisar": "⚠️ IA-qa mana allintachu yachan: mikunakuna chiqap kasqanta qaway.",
    "plato.privacidad": "🔒 Fotopi runa rikurirqa: fotoqa manam waqaychakurqachu. Platollata fotografiay.",
    "plato.ninguno": "Mana mikunakuna riqsikurqachu.",
    "plato.excelente": "¡Sumaq plato! 💪",
    "plato.mas": "Huk yuyaychakuy:",
    "plato.mejorar": "Allinchanapaq:",
    "plato.porque": "Puntajepa imaraykun (kastilla simipi)",
    // Suplemento
    "sup.h": "💊 ¿Kunan punchaw suplementonta qurqankichu?",
    "sup.si": "✅ Arí, qurqani",
    "sup.no": "❌ Manam qurqanichu",
    "sup.nota": "¿Imapas nanarqachu, imanaqmi? <span class=\"muted\">(munaspaqa)</span>",
    "sup.nota.ph": "Ej.: tukurunña, aqtun, mana munanchu",
    "sup.ya": "✅ Kunan suplemento qusqaykitaqa qillqarqankiñam. ¡Allinmi!",
    "sup.falta": "⏰ Kunan punchawpa suplementontaqa manaraqmi qillqankichu.",
    "sup.esquema": "Establecimientopa nisqan:",
    "sup.sin_esquema": "Establecimientoqa manaraqmi esquemata qillqanchu. Suplementota qusunkiku chayqa, kaypi qillqallaytaq.",
    "sup.ok": "¡Allinmi! Qillqasqañam 💪",
    "sup.no_ok": "Qillqasqañam. Paqarinqa ama qunqankichu.",
    "sup.molestia": "Qillqasqañam. Salud personalman willasaqku nanasqanmanta.",
    // Mi niño/a
    "nino.codigo": "código",
    "nino.hierro": "Kunan punchaw mikusqanpa hierron",
    "nino.adherencia": "Suplementoyuq punchawkuna (14 punchaw)",
    "nino.control": "Hamuq control",
    "nino.vencido": "Controlnin pasarunña: establecimientoman riy",
    "kpi.hoy": "kunan",
    "kpi.sup_ok": "Kunan ✅",
    "kpi.sup_falta": "Kunan manaraq",
    "semana.h": "📅 Qipa 7 punchaw",
    "semana.leyenda": "Barrakuna: mikunapa hierron (mg). 💊 = suplemento qusqa.",
    "borrar.h": "🗑️ Datoykunata pichay",
    "borrar.p": "Pichakunqa wawayki, mikusqankuna, fotokuna, suplemento qusqayki, hemoglobina dosajenkunapas. <b>Manañam kutichiyta atikunchu.</b> Establecimiento de saludqa manañam kay registrota qawanqañachu.",
    "borrar.label": "Chiqapchanapaq código familiarniykita qillqay",
    "borrar.btn": "Datoykunata pichay",
    "borrar.no_coincide": "Códigoqa manam tupanchu.",
    "borrar.confirmar": "¿Chiqapchu? Wawaykipa llapan datonkuna pichakunqa, manañam kutichiyta atikunchu.",
    "borrar.listo": "Datoykikunaqa pichasqañam.",
    // Recetas
    "recetas.h": "🍲 Kunan punchawpa hierronta huntachinapaq recetakuna",
    "recetas.desde": "killamanta",
    "recetas.acompana": "kaywan qaray:",
    "recetas.ninguna": "Kay watanpaq mana recetakuna kanchu.",
    // Asistente
    "chat.h": "💬 Kallpata tapuy",
    "chat.hola": "¡Allillanchu! Tapuway: ima mikunakunam aswan hierroyuq, imatam ruwanki wawayki suplementota mana munaptin, utaq imaynatam sangrecitata yanunki. Runasimipi qillqay. (Kutichiyniyqa kastilla simipi kanman.)",
    "chat.ph": "Tapukuyniykita qillqay…",
    "chat.aria": "Tapukuyniyki",
    "chat.enviar": "Apachiy",
    "chat.esperando": "Suyachkan…",
    "chat.pensando": "Kallpa yuyaymanachkan",
    "chat.q1": "¿Ima mikunakunam aswan hierroyuq?",
    "chat.q2": "¿Té hierrota qichunchu?",
    "chat.q3": "Suplementota mana munanchu, ¿imatam ruwasaq?",
    // Diálogo del código
    "cod.h": "✅ Qillqasqañam",
    "cod.p": "Kaymi <b>código familiar</b>: <b id=\"d-alias\"></b>. Huk celularmanta yaykunaykipaq, establecimiento de salud tarisunaykipaqpas munakunmi.",
    "cod.copiar": "📋 Códigota copiay",
    "cod.carne": "Wawaykipa control carnetninpi (CRED) qillqaykuytaq.",
    "cod.ok": "Códigoyta qillqarqaniñam utaq copiarqaniñam",
    "cod.seguir": "Qatiy",
    "cod.copiado": "Código copiasqañam",
    "cod.manual": "Copianaykipaq códigota ñitiykuy",
  };

  const t = (key, es) => (lang === "qu" && QU[key]) || es;

  function apply(root = document) {
    document.documentElement.lang = lang === "qu" ? "qu" : "es";
    if (lang !== "qu") return;   // el HTML ya está en castellano
    root.querySelectorAll("[data-i18n]").forEach((el) => { if (QU[el.dataset.i18n]) el.innerHTML = QU[el.dataset.i18n]; });
    root.querySelectorAll("[data-i18n-ph]").forEach((el) => { if (QU[el.dataset.i18nPh]) el.placeholder = QU[el.dataset.i18nPh]; });
    root.querySelectorAll("[data-i18n-aria]").forEach((el) => { if (QU[el.dataset.i18nAria]) el.setAttribute("aria-label", QU[el.dataset.i18nAria]); });
  }

  function set(next) {
    try { localStorage.setItem(KEY, next); } catch (_) { }
    location.reload();
  }

  /* Botón del encabezado: muestra el OTRO idioma ("Runasimi" en castellano, "Castellano" en quechua). */
  function toggle(btn) {
    if (!btn) return;
    btn.hidden = false;
    btn.onclick = (e) => { e.preventDefault(); set(lang === "qu" ? "es" : "qu"); };
  }

  return { get lang() { return lang; }, t, apply, toggle, QU };
})();
