/* MyPantry — interface. Toda a regra de negócio (validação, datas, persistência) fica no Python. */
"use strict";

const $ = (id) => document.getElementById(id);
const state = { itens: [], alertas: [], lista: [], hoje: "", icons: {}, semanas_alerta: 3 };
let mode = "normal";                 // "normal" | "remove"
let selectedId = null;               // item selecionado (modo normal)
const marked = new Set();            // itens marcados (modo remover)
let editingId = null;                // null = adicionando
let modalLocal = "armario";
let toastTimer = null;

const LOCAIS = { armario: "Armário", geladeira: "Geladeira", freezer: "Freezer" };
const LOCAL_ORDER = ["armario", "geladeira", "freezer"];
const LOCAL_ICON = { armario: "armario", geladeira: "geladeira", freezer: "freezer" };
const SORTS = {
  validade:   { label: "Validade",   asc: "Mais próxima primeiro", desc: "Mais distante primeiro" },
  nome:       { label: "A–Z",        asc: "A → Z",                 desc: "Z → A" },
  quantidade: { label: "Quantidade", asc: "Menor → maior",         desc: "Maior → menor" },
};
const LISTA_FILTROS = { tudo: "Tudo", falta: "Em falta", acabando: "Acabando", vencido: "Vencido" };

/* ---------- preferências da interface (lembradas entre aberturas) ---------- */
const prefs = { sortKey: "nome", sortDir: "asc", view: "todos", panel: "alertas", lf: "tudo" };
try {
  const s = JSON.parse(localStorage.getItem("mypantry.prefs") || "null");
  if (s) {
    if (SORTS[s.sortKey]) prefs.sortKey = s.sortKey;
    if (["asc", "desc"].includes(s.sortDir)) prefs.sortDir = s.sortDir;
    if (s.view === "todos" || LOCAIS[s.view]) prefs.view = s.view;
    if (["alertas", "lista"].includes(s.panel)) prefs.panel = s.panel;
    if (LISTA_FILTROS[s.lf]) prefs.lf = s.lf;
  }
} catch (_) { /* sem armazenamento: usa o padrão */ }
function savePrefs() { try { localStorage.setItem("mypantry.prefs", JSON.stringify(prefs)); } catch (_) {} }

const api = () => window.pywebview.api;

/* ---------- utilidades ---------- */
function esc(s) { const d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
function icon(name) { return `<i data-icon="${name}">${state.icons[name] || ""}</i>`; }
function fillIcons(root = document) {
  root.querySelectorAll("i[data-icon]").forEach((el) => {
    if (!el.firstChild && state.icons[el.dataset.icon]) el.innerHTML = state.icons[el.dataset.icon];
  });
}
function brDate(iso) { const [y, m, d] = iso.split("-"); return `${d}/${m}/${y}`; }
function norm(s) { return s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
function plural(n, one, many) { return `${n} ${n === 1 ? one : many}`; }
function toast(msg, kind = "ok") {
  const t = $("toast"); t.textContent = msg; t.className = "toast " + kind; t.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => (t.hidden = true), 3200);
}
function diasTexto(dias) {
  if (dias < 0) return `Venceu há ${plural(-dias, "dia", "dias")}`;
  if (dias === 0) return "Vence hoje";
  if (dias === 1) return "Vence amanhã";
  return `Vence em ${dias} dias`;
}

/* ---------- ordenação dos cartões ---------- */
function sortItems(list) {
  const dir = prefs.sortDir === "asc" ? 1 : -1;
  const byName = (a, b) => a.nome.localeCompare(b.nome, "pt-BR", { sensitivity: "base" });
  return [...list].sort((a, b) => {
    let r = 0;
    if (prefs.sortKey === "nome") r = byName(a, b);
    else if (prefs.sortKey === "validade") r = a.validade < b.validade ? -1 : a.validade > b.validade ? 1 : 0;
    else r = a.quantidade - b.quantidade;
    return r !== 0 ? r * dir : byName(a, b);   // empate: desempata por nome
  });
}

/* ---------- menus (só um aberto por vez) ---------- */
const MENUS = { filterMenu: "btnFilter", weeksMenu: "btnWeeks", viewMenu: "btnView", listFilterMenu: "btnListFilter" };
function toggleMenu(id, open) {
  for (const [menuId, btnId] of Object.entries(MENUS)) {
    const show = menuId === id && (open === undefined ? $(menuId).hidden : open);
    $(menuId).hidden = !show;
    $(btnId).setAttribute("aria-expanded", String(show));
  }
}
function closeMenus() { toggleMenu(null, false); }
function anyMenuOpen() { return Object.keys(MENUS).some((id) => !$(id).hidden); }

/* ---------- Sua lista: quais entradas casam com cada filtro ---------- */
function listaMatch(e, f) {
  if (f === "tudo") return true;
  if (f === "falta") return e.tipo === "acabou";
  if (f === "acabando") return e.tipo !== "acabou" && e.acabando;
  if (f === "vencido") return e.tipo !== "acabou" && e.vencido;
  return false;
}

/* ---------- renderização: coluna esquerda ---------- */
function cardHtml(i) {
  const cls = ["card", "st-" + i.status];
  if (mode === "remove" ? marked.has(i.id) : i.id === selectedId) cls.push(mode === "remove" ? "marked" : "selected");
  return `<div class="${cls.join(" ")}" data-id="${i.id}">
    <div class="card-top">
      <span class="tile">${icon("cesta")}</span><h4 title="${esc(i.nome)}">${esc(i.nome)}</h4>
      ${i.acabando ? '<span class="chip yellow" title="Restam 1/3 ou menos da quantidade ideal">Acabando</span>' : ""}
    </div>
    <div class="card-meta">
      <span class="d">${icon("calendario")}${brDate(i.validade)}</span>
      <span class="qty" title="Ideal: ${i.ideal}">
        <button class="qty-btn" data-d="-1" title="Diminuir (ao zerar, vai para Sua lista)">−</button>
        <b>${i.quantidade}</b>
        <button class="qty-btn" data-d="1" title="Aumentar">+</button>
      </span>
    </div></div>`;
}

function renderPantry() {
  const q = norm($("search").value.trim());
  const view = prefs.view;
  const inView = state.itens.filter((i) => view === "todos" || i.local === view);
  const shown = inView.filter((i) => !q || norm(i.nome).includes(q));

  $("viewTitle").textContent = view === "todos" ? "Sua Despensa" : LOCAIS[view];
  const vi = $("viewIcon"); vi.dataset.icon = view === "todos" ? "cesta" : LOCAL_ICON[view];
  vi.innerHTML = state.icons[vi.dataset.icon] || "";
  $("countTotal").textContent = inView.length;
  $("clearSearch").hidden = !q;

  const grid = $("grid");
  grid.classList.toggle("removing", mode === "remove");
  if (!inView.length) {
    grid.innerHTML = `<div class="empty">${icon("cesta")}<b>${view === "todos" ? "Sua despensa está vazia" : LOCAIS[view] + " vazio"}</b>Clique em “Adicionar” para cadastrar um produto.</div>`;
  } else if (!shown.length) {
    grid.innerHTML = `<div class="empty">${icon("lupa")}<b>Nenhum resultado</b>Nada encontrado para “${esc($("search").value.trim())}”.</div>`;
  } else if (view === "todos") {
    // "Sua Despensa" mostra os três locais de uma vez, em seções
    grid.innerHTML = LOCAL_ORDER.map((loc) => {
      const group = sortItems(shown.filter((i) => i.local === loc));
      if (!group.length) return "";
      return `<section class="group"><h3 class="group-title">${icon(LOCAL_ICON[loc])}${LOCAIS[loc]}<span>${group.length}</span></h3>
        <div class="cards">${group.map(cardHtml).join("")}</div></section>`;
    }).join("");
  } else {
    grid.innerHTML = `<div class="cards">${sortItems(shown).map(cardHtml).join("")}</div>`;
  }

  // menu de locais (contagens)
  document.querySelectorAll("#viewMenu .menu-item").forEach((el) => {
    const v = el.dataset.view, on = v === view;
    el.classList.toggle("active", on);
    el.querySelector("em").textContent = (v === "todos" ? state.itens.length : state.itens.filter((i) => i.local === v).length);
  });
}

/* ---------- renderização: coluna direita (Alertas! / Sua lista) ---------- */
function listaCard(e) {
  const loc = LOCAIS[e.local] || "";
  if (e.tipo === "acabou") {
    return `<div class="alert-card acabou">
      <span class="ic">${icon("caixa")}</span>
      <div class="t"><b title="${esc(e.nome)}">${esc(e.nome)}</b><small>Acabou · ${loc}<br>Ideal: ${e.ideal} un.</small></div>
      <div class="acts">
        <button class="btn small" data-act="repor" data-id="${e.id}" title="Cadastrar de novo na despensa">${icon("mais")}Repor</button>
        <button class="btn small icon-only" data-act="dispensar" data-id="${e.id}" title="Tirar da lista">${icon("x")}</button>
      </div></div>`;
  }
  const linhas = [];
  if (e.vencido) linhas.push(`${diasTexto(e.dias)} · ${brDate(e.validade)}`);
  if (e.acabando) linhas.push(`Quase acabando: restam ${e.quantidade} de ${e.ideal}`);
  return `<div class="alert-card ${e.vencido ? "vencido" : "acabando"}">
    <span class="ic">${icon(e.vencido ? "alerta" : "caixa")}</span>
    <div class="t"><b title="${esc(e.nome)}">${esc(e.nome)}</b><small>${linhas.join("<br>")}</small></div>
    <span class="q">${loc}</span></div>`;
}

function renderRight() {
  const isLista = prefs.panel === "lista";
  $("rightPanel").classList.toggle("mode-lista", isLista);
  $("modeTitle").textContent = isLista ? "Sua lista" : "Alertas!";
  const ic = $("modeIcon"); ic.dataset.icon = isLista ? "caixa" : "alerta"; ic.innerHTML = state.icons[ic.dataset.icon] || "";
  $("weeksWrap").hidden = isLista;
  $("listFilterWrap").hidden = !isLista;
  const list = $("alertList");

  if (!isLista) {
    const w = state.semanas_alerta || 3, nome = w === 1 ? "1 semana" : `${w} semanas`;
    $("countAlerts").textContent = state.alertas.length;
    $("weeksLabel").textContent = nome;
    $("legend").innerHTML = `<span><b class="dot red"></b>Vencido</span><span><b class="dot orange"></b>Vence em até ${nome}</span><span><b class="dot green"></b>Em dia</span>`;
    document.querySelectorAll("#weeksMenu .menu-item").forEach((el) => {
      const on = Number(el.dataset.weeks) === w;
      el.classList.toggle("active", on);
      el.querySelector("em").textContent = on ? "✓ atual" : "";
    });
    list.innerHTML = !state.alertas.length
      ? `<div class="empty">${icon("relogio")}<b>Tudo em dia!</b>Nenhum produto vencido ou perto de vencer.</div>`
      : state.alertas.map((i) => `
        <div class="alert-card ${i.status}">
          <span class="ic">${icon(i.status === "vencido" ? "alerta" : "relogio")}</span>
          <div class="t"><b title="${esc(i.nome)}">${esc(i.nome)}</b><small>${diasTexto(i.dias)} · ${brDate(i.validade)}</small></div>
          <span class="q">${i.quantidade} un.</span>
        </div>`).join("");
  } else {
    const f = prefs.lf;
    const visiveis = state.lista.filter((e) => listaMatch(e, f));
    $("countAlerts").textContent = visiveis.length;
    $("listFilterLabel").textContent = LISTA_FILTROS[f];
    $("legend").innerHTML = `<span><b class="dot purple"></b>Acabou</span><span><b class="dot yellow"></b>Quase acabando</span><span><b class="dot red"></b>Vencido</span>`;
    document.querySelectorAll("#listFilterMenu .menu-item").forEach((el) => {
      const k = el.dataset.lf;
      el.classList.toggle("active", k === f);
      el.querySelector("em").textContent = state.lista.filter((e) => listaMatch(e, k)).length;
    });
    const vazio = { tudo: "Nada precisa de reposição.", falta: "Nenhum produto em falta.", acabando: "Nenhum produto acabando.", vencido: "Nenhum produto vencido." }[f];
    list.innerHTML = visiveis.length
      ? visiveis.map(listaCard).join("")
      : `<div class="empty">${icon("caixa")}<b>Tudo certo!</b>${vazio}</div>`;
  }
}

function renderFilterMenu() {
  document.querySelectorAll("#filterMenu .menu-item").forEach((el) => {
    const k = el.dataset.sort, on = k === prefs.sortKey;
    el.classList.toggle("active", on);
    el.querySelector("em").textContent = on ? SORTS[k][prefs.sortDir] : "";
  });
  const isDefault = prefs.sortKey === "nome" && prefs.sortDir === "asc";
  $("filterLabel").textContent = isDefault ? "" : `· ${SORTS[prefs.sortKey].label} ${prefs.sortDir === "asc" ? "↑" : "↓"}`;
}

function render() {
  const [y, m, d] = state.hoje.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  $("today").textContent = "Hoje, " + dt.toLocaleDateString("pt-BR", { weekday: "long", day: "2-digit", month: "2-digit", year: "numeric", timeZone: "UTC" }) + " · Brasília";

  renderPantry();
  renderRight();
  renderFilterMenu();

  $("btnEdit").disabled = mode === "remove" || !selectedId;
  $("btnAdd").disabled = mode === "remove";
  $("btnRemove").classList.toggle("active", mode === "remove");
  $("removeBar").hidden = mode !== "remove";
  $("btnConfirmRemove").disabled = marked.size === 0;
  $("removeText").textContent = marked.size
    ? `${plural(marked.size, "item selecionado", "itens selecionados")} para remover`
    : "Selecione os itens que deseja remover";
  fillIcons();
}

function applyState(s) {
  Object.assign(state, s);
  if (selectedId && !state.itens.some((i) => i.id === selectedId)) selectedId = null;
  for (const id of [...marked]) if (!state.itens.some((i) => i.id === id)) marked.delete(id);
  render();
}

/* ---------- modo remover ---------- */
function enterRemove() { mode = "remove"; selectedId = null; marked.clear(); render(); }
function exitRemove() { mode = "normal"; marked.clear(); render(); }

function askConfirm() {
  if (!marked.size) return;
  const nomes = state.itens.filter((i) => marked.has(i.id)).map((i) => `<b>${esc(i.nome)}</b>`);
  const lista = nomes.length > 4 ? nomes.slice(0, 4).join(", ") + ` e mais ${nomes.length - 4}` : nomes.join(", ");
  $("confirmText").innerHTML = `Você vai remover ${plural(marked.size, "item", "itens")}: ${lista}.<br>Eles serão excluídos da despensa e <b>não</b> irão para Sua lista. Essa ação não pode ser desfeita.`;
  $("confirm").hidden = false;
  $("confirmYes").focus();
}
async function doRemove() {
  const r = await api().remove_items([...marked]);
  $("confirm").hidden = true;
  marked.clear(); mode = "normal";
  applyState(r.state);
  toast(plural(r.removed, "item removido", "itens removidos"));
}

/* ---------- botões + e − do cartão ---------- */
async function adjust(id, delta) {
  const r = await api().adjust_quantity(id, delta);
  if (!r || !r.ok) return;
  applyState(r.state);
  if (r.acabou) toast(`“${r.nome}” acabou e foi para Sua lista`, "warn");
}

/* ---------- modal de produto ---------- */
const FIELDS = { nome: "Nome", validade: "Data", quantidade: "Qtd", ideal: "Ideal", local: "Local" };
function clearErrors() {
  Object.values(FIELDS).forEach((k) => { $("e" + k).textContent = ""; $("f" + k).closest(".field").classList.remove("invalid"); });
}
function showErrors(errors) {
  let first = null;
  for (const [campo, msg] of Object.entries(errors)) {
    const k = FIELDS[campo]; if (!k) continue;
    $("e" + k).textContent = msg; $("f" + k).closest(".field").classList.add("invalid");
    first = first || $("f" + k);
  }
  if (first && first.focus) first.focus();
}
function setLocal(v) {
  modalLocal = v;
  document.querySelectorAll("#fLocal button").forEach((b) => {
    const on = b.dataset.local === v;
    b.classList.toggle("on", on); b.setAttribute("aria-checked", String(on));
  });
}
function openModal(item = null, prefill = null) {
  editingId = item ? item.id : null;
  $("modalTitle").textContent = item ? "Editar produto" : prefill ? "Repor produto" : "Adicionar produto";
  const src = item || prefill || {};
  $("fNome").value = src.nome || "";
  $("fData").value = item ? brDate(item.validade) : "";
  $("fQtd").value = item ? item.quantidade : "";
  $("fIdeal").value = src.ideal || "";
  $("fIdeal").dataset.touched = src.ideal ? "1" : "";          // enquanto "0", a ideal acompanha a quantidade
  setLocal(src.local || (prefs.view !== "todos" ? prefs.view : "armario"));
  clearErrors();
  $("modal").hidden = false;
  setTimeout(() => $("fNome").focus(), 30);
}
function closeModal() { $("modal").hidden = true; }

async function saveModal() {
  clearErrors();
  const nome = $("fNome").value, data = $("fData").value, qtd = $("fQtd").value, ideal = $("fIdeal").value;
  const r = editingId
    ? await api().update_item(editingId, nome, data, qtd, modalLocal, ideal)
    : await api().add_item(nome, data, qtd, modalLocal, ideal);
  if (!r.ok) return showErrors(r.errors);
  const wasEdit = !!editingId;
  closeModal();
  applyState(r.state);
  toast(wasEdit ? "Produto atualizado" : "Produto adicionado");
}

/* máscara DD/MM/AAAA e somente dígitos nas quantidades */
$("fData").addEventListener("input", (e) => {
  const digits = e.target.value.replace(/\D/g, "").slice(0, 8);
  let out = digits.slice(0, 2);
  if (digits.length > 2) out += "/" + digits.slice(2, 4);
  if (digits.length > 4) out += "/" + digits.slice(4);
  e.target.value = out;
});
$("fQtd").addEventListener("input", (e) => {
  e.target.value = e.target.value.replace(/\D/g, "");
  if (!$("fIdeal").dataset.touched) $("fIdeal").value = e.target.value;   // sugere ideal = quantidade
});
$("fIdeal").addEventListener("input", (e) => {
  e.target.value = e.target.value.replace(/\D/g, "");
  e.target.dataset.touched = "1";
});
$("fLocal").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setLocal(b.dataset.local); });

/* ---------- eventos ---------- */
$("btnAdd").onclick = () => openModal();
$("btnEdit").onclick = () => { const it = state.itens.find((i) => i.id === selectedId); if (it) openModal(it); };
$("btnRemove").onclick = () => (mode === "remove" ? exitRemove() : enterRemove());
$("btnCancelRemove").onclick = exitRemove;
$("btnConfirmRemove").onclick = askConfirm;
$("confirmNo").onclick = () => ($("confirm").hidden = true);
$("confirmYes").onclick = doRemove;
$("modalClose").onclick = $("modalCancel").onclick = closeModal;
$("modalSave").onclick = saveModal;
$("search").addEventListener("input", render);
$("clearSearch").onclick = () => { $("search").value = ""; render(); $("search").focus(); };

// ordenação
$("btnFilter").onclick = (e) => { e.stopPropagation(); toggleMenu("filterMenu"); };
$("filterMenu").addEventListener("click", (e) => {
  const item = e.target.closest(".menu-item"); if (!item) return;
  const k = item.dataset.sort;
  if (k === prefs.sortKey) prefs.sortDir = prefs.sortDir === "asc" ? "desc" : "asc";   // mesmo critério: inverte
  else { prefs.sortKey = k; prefs.sortDir = "asc"; }
  savePrefs(); render();
});

// título da esquerda: despensa / armário / geladeira / freezer
$("btnView").onclick = (e) => { e.stopPropagation(); toggleMenu("viewMenu"); };
$("viewMenu").addEventListener("click", (e) => {
  const item = e.target.closest(".menu-item"); if (!item) return;
  prefs.view = item.dataset.view; selectedId = null; savePrefs(); closeMenus(); render();
});

// título da direita: Alertas! <-> Sua lista
$("btnMode").onclick = () => { prefs.panel = prefs.panel === "alertas" ? "lista" : "alertas"; savePrefs(); closeMenus(); render(); };

// Alertas: semanas
$("btnWeeks").onclick = (e) => { e.stopPropagation(); toggleMenu("weeksMenu"); };
$("weeksMenu").addEventListener("click", async (e) => {
  const item = e.target.closest(".menu-item"); if (!item) return;
  const r = await api().set_alert_weeks(Number(item.dataset.weeks));
  closeMenus();
  if (r.ok) applyState(r.state);
});

// Sua lista: filtro
$("btnListFilter").onclick = (e) => { e.stopPropagation(); toggleMenu("listFilterMenu"); };
$("listFilterMenu").addEventListener("click", (e) => {
  const item = e.target.closest(".menu-item"); if (!item) return;
  prefs.lf = item.dataset.lf; savePrefs(); closeMenus(); render();
});

// Sua lista: repor / tirar da lista
$("alertList").addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-act]"); if (!btn) return;
  const entry = state.lista.find((x) => x.id === btn.dataset.id);
  if (btn.dataset.act === "repor" && entry) openModal(null, entry);
  if (btn.dataset.act === "dispensar") {
    const r = await api().dismiss_falta(btn.dataset.id);
    if (r.ok) { applyState(r.state); toast("Removido de Sua lista"); }
  }
});

document.addEventListener("click", (e) => { if (!e.target.closest(".filter, .weeks, .title-wrap")) closeMenus(); });

$("grid").addEventListener("click", (e) => {
  const qb = e.target.closest(".qty-btn");
  if (qb) {                                    // + / − não selecionam o cartão
    if (mode === "remove") return;
    adjust(qb.closest(".card").dataset.id, Number(qb.dataset.d));
    return;
  }
  const card = e.target.closest(".card"); if (!card) return;
  const id = card.dataset.id;
  if (mode === "remove") { marked.has(id) ? marked.delete(id) : marked.add(id); }
  else { selectedId = selectedId === id ? null : id; }
  render();
});
$("grid").addEventListener("dblclick", (e) => {
  if (e.target.closest(".qty")) return;        // cliques rápidos no +/− não abrem a edição
  const card = e.target.closest(".card"); if (!card || mode === "remove") return;
  selectedId = card.dataset.id;
  openModal(state.itens.find((i) => i.id === selectedId));
});

document.addEventListener("keydown", (e) => {
  if (e.key === "F11") { e.preventDefault(); api().toggle_fullscreen(); return; }
  if (e.key === "Escape") {
    if (anyMenuOpen()) closeMenus();
    else if (!$("confirm").hidden) $("confirm").hidden = true;
    else if (!$("modal").hidden) closeModal();
    else if (mode === "remove") exitRemove();
    return;
  }
  if (e.key === "Enter") {
    if (!$("modal").hidden) { e.preventDefault(); saveModal(); }
    else if (!$("confirm").hidden) { e.preventDefault(); doRemove(); }
  }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") { e.preventDefault(); $("search").focus(); }
});
[$("modal"), $("confirm")].forEach((ov) => ov.addEventListener("mousedown", (e) => { if (e.target === ov) ov.hidden = true; }));

/* ---------- inicialização ---------- */
async function init() {
  state.icons = await api().get_icons();
  $("logo").innerHTML = state.icons.logo || "";
  applyState(await api().get_state());
  fillIcons();
  // reavalia a data a cada minuto (virou meia-noite? os alertas se atualizam sozinhos)
  setInterval(async () => { if (document.visibilityState === "visible") applyState(await api().get_state()); }, 60000);
}
window.addEventListener("pywebviewready", init);
