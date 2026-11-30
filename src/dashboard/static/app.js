const loginView = document.querySelector("#login-view");
const editorView = document.querySelector("#editor-view");
const statusNode = document.querySelector("#status");
const guildSelect = document.querySelector("#guild-select");
const channelSelect = document.querySelector("#channel-select");
const fieldNames = ["enabled", "tag", "title", "subtitle", "channel_id", "accent_color", "text_color", "muted_color", "background_color"];
let csrf = "";
let assets = { background: false, font: false };

function setStatus(message) { statusNode.textContent = message; }
function config() {
  return Object.fromEntries(fieldNames.map((name) => [name, name === "enabled" ? document.querySelector(`#${name}`).checked : name === "channel_id" ? (document.querySelector(`#${name}`).value || null) : document.querySelector(`#${name}`).value]));
}
function setConfig(value) {
  for (const name of fieldNames) {
    const node = document.querySelector(`#${name}`);
    if (name === "enabled") node.checked = value[name];
    else node.value = value[name];
  }
}
async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.method && options.method !== "GET") headers.set("X-CSRF-Token", csrf);
  const response = await fetch(path, { ...options, headers });
  if (!response.ok) throw new Error(await response.text());
  return response;
}
async function loadGuild() {
  setStatus("Cargando configuración…");
  const response = await api(`/api/guilds/${guildSelect.value}/settings`);
  const data = await response.json();
  setConfig(data.settings);
  assets = { background: data.settings.background_asset, font: data.settings.font_asset };
  updateAssetStatus();
  channelSelect.replaceChildren(...data.channels.map((channel) => new Option(`#${channel.name}`, channel.id)));
  const designated = document.querySelector("#channel_id");
  designated.replaceChildren(new Option("Canal del sistema / automático", ""), ...data.channels.map((channel) => new Option(`#${channel.name}`, channel.id)));
  designated.value = data.settings.channel_id || "";
  if (data.settings.channel_id && data.channels.some((channel) => channel.id === data.settings.channel_id)) channelSelect.value = data.settings.channel_id;
  if (!data.channels.length) channelSelect.add(new Option("No hay canales con permisos de adjuntos", ""));
  setStatus("Configuración cargada.");
  await updatePreview();
}
function updateAssetStatus() {
  document.querySelector("#background-status").textContent = assets.background ? "Fondo personalizado" : "Fondo generado";
  document.querySelector("#font-status").textContent = assets.font ? "Fuente personalizada" : "Fuente predeterminada";
}
async function updatePreview() {
  setStatus("Generando vista previa…");
  const response = await api(`/api/guilds/${guildSelect.value}/preview`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(config()),
  });
  const image = document.querySelector("#preview-image");
  if (image.dataset.url) URL.revokeObjectURL(image.dataset.url);
  image.dataset.url = URL.createObjectURL(await response.blob());
  image.src = image.dataset.url;
  setStatus("Vista previa actualizada.");
}
async function uploadFile(kind, file) {
  if (!file) return;
  const form = new FormData(); form.append("file", file);
  await api(`/api/guilds/${guildSelect.value}/assets/${kind}`, { method: "POST", body: form });
  assets[kind] = true; updateAssetStatus(); setStatus("Recurso cargado."); await updatePreview();
}
async function importUrl(kind) {
  const input = document.querySelector(`#${kind}-url`);
  if (!input.value) { setStatus("Pega primero el enlace directo al archivo."); return; }
  await api(`/api/guilds/${guildSelect.value}/assets/${kind}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: input.value }),
  });
  assets[kind] = true; input.value = ""; updateAssetStatus(); setStatus("Recurso importado."); await updatePreview();
}
async function removeAsset(kind) {
  await api(`/api/guilds/${guildSelect.value}/assets/${kind}`, { method: "DELETE" });
  assets[kind] = false; updateAssetStatus(); setStatus("Recurso personalizado eliminado."); await updatePreview();
}

document.querySelector("#logout").addEventListener("click", async () => {
  await api("/logout", { method: "POST" }); location.reload();
});
guildSelect.addEventListener("change", () => loadGuild().catch((error) => setStatus(error.message)));
document.querySelector("#save").addEventListener("click", async () => {
  try {
    await api(`/api/guilds/${guildSelect.value}/settings`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(config()) });
    setStatus("Cambios guardados. Se aplicarán a las próximas bienvenidas.");
  } catch (error) { setStatus(error.message); }
});
document.querySelector("#preview").addEventListener("click", () => updatePreview().catch((error) => setStatus(error.message)));
document.querySelector("#send-test").addEventListener("click", async () => {
  try {
    setStatus("Enviando tarjeta de prueba…");
    await api(`/api/guilds/${guildSelect.value}/test`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ channel_id: channelSelect.value, settings: config() }) });
    setStatus("Tarjeta de prueba enviada.");
  } catch (error) { setStatus(error.message); }
});
document.querySelectorAll("[data-asset]").forEach((button) => button.addEventListener("click", () => importUrl(button.dataset.asset).catch((error) => setStatus(error.message))));
document.querySelectorAll("[data-remove]").forEach((button) => button.addEventListener("click", () => removeAsset(button.dataset.remove).catch((error) => setStatus(error.message))));
for (const kind of ["background", "font"]) document.querySelector(`#${kind}-file`).addEventListener("change", (event) => uploadFile(kind, event.target.files[0]).catch((error) => setStatus(error.message)));

api("/api/session").then((response) => response.json()).then(async (data) => {
  csrf = data.csrf;
  document.querySelector("#username").textContent = data.user;
  document.querySelector("#account").hidden = false;
  loginView.hidden = true; editorView.hidden = false;
  guildSelect.replaceChildren(...data.guilds.map((guild) => new Option(guild.name, guild.id)));
  if (!data.guilds.length) { setStatus("No encontré servidores donde seas administrador y Miki esté presente."); return; }
  loadGuild().catch((error) => setStatus(error.message));
}).catch(() => { loginView.hidden = false; editorView.hidden = true; });
