/* HA2Alexa panel: plain web component, no build step and no external requests. */
const TEXT = {
  pt: {
    title: "Alexa", search: "Buscar por nome, cômodo ou entidade", exposed: "Expostos", all: "Todos",
    domains: "Todos os tipos", others: "Outros", name: "Nome na Alexa", type: "Tipo", auto: "auto",
    standby: "Em espera: o YAML ainda responde à Alexa. Confira a lista, remova a seção smart_home: do YAML e reinicie o Home Assistant.",
    nosync: "Avisos automáticos inativos. Depois de salvar, diga “Alexa, descobrir dispositivos”.",
    relink: "A Alexa ainda não autorizou os avisos automáticos. No app da Alexa, desative e ative a skill, entrando com o login do Home Assistant. Depois toque em Reenviar tudo. Isso pode esvaziar grupos e rotinas. Se o aviso continuar, a sua Lambda pode não estar repassando a autorização: veja o guia da Lambda no repositório do HA2Alexa.",
    stopped: "A Alexa parou de aceitar os avisos. Toque em Reenviar tudo. Se falhar, veja o que fazer em Configurações → Reparos.",
    pending: (n) => `${n} ${n === 1 ? "mudança ainda não chegou" : "mudanças ainda não chegaram"} à Alexa. A integração vai tentar de novo sozinha.`,
    new: "Novos", ignore: "Ignorar", ignoreRow: "Sai desta aba ao salvar. Continua em Todos.",
    ignoreShown: (n) => `Ignorar ${n} desta lista`, noDevice: "Sem aparelho",
    ignoring: (n) => `${n} ${n === 1 ? "será ignorado" : "serão ignorados"}, sem sair de Todos`,
    connection: "Conexão", guide: "Ver o guia", commands: "Últimos comandos",
    commandsNote: "Só na memória: some ao reiniciar o Home Assistant.",
    noCommands: "Nenhum comando desde que o Home Assistant iniciou. Peça algo à Alexa.",
    c_incoming: "Alexa → Home Assistant", c_authorization: "Autorização da Alexa", c_outgoing: "Home Assistant → Alexa",
    c_standby: "Em espera: o YAML ainda responde à Alexa.",
    incoming: {
      ok: "Os pedidos da Alexa estão chegando.",
      quiet: "Nada chega há mais de um dia. Peça algo à Alexa para conferir.",
      never: "Nenhum pedido chegou ainda. Se a Alexa não responde, o problema está antes daqui: na skill, na Lambda ou no acesso externo ao Home Assistant.",
    },
    authorization: {
      ok: "Recebida e aceita.",
      no_credentials: "Opcional. Sem client ID e secret a voz funciona, mas a Alexa não é avisada das mudanças. Preencha em Reconfigurar, no menu da integração.",
      stopped: "A Alexa parou de aceitar os avisos. Toque em Reenviar tudo. Se falhar, veja Configurações → Reparos.",
      exchange_failed: "O código da Alexa chegou, mas a troca dele pela autorização falhou. Confira o client ID e o secret em Reconfigurar e se api.amazon.com está liberado. Depois desative e ative a skill.",
      not_received: "Os pedidos chegam, mas a autorização nunca chegou. Desative e ative a skill no app da Alexa, o que pode esvaziar grupos e rotinas. Se continuar assim, a sua Lambda pode não estar repassando o AcceptGrant.",
      never: "Chega quando a skill é ativada no app da Alexa.",
    },
    outgoing: {
      ok: "Todas as mudanças chegaram.", idle: "Nenhum envio registrado ainda. Toque em Reenviar tudo para testar.",
      no_credentials: "Desligado. Depois de mudar algo, diga “Alexa, descobrir dispositivos”.",
      waiting: "Esperando a autorização da Alexa.",
      pending: (n) => `${n} ${n === 1 ? "mudança esperando" : "mudanças esperando"}. Nova tentativa automática.`,
      unreachable: (n) => `${n} ${n === 1 ? "mudança esperando" : "mudanças esperando"}: a Alexa não pôde ser alcançada. Confira se api.amazonalexa.com está liberado no firewall e no bloqueador de DNS.`,
      no_token: (n) => `${n} ${n === 1 ? "mudança esperando" : "mudanças esperando"}: a autorização não pôde ser renovada. Confira se api.amazon.com está liberado no firewall e no bloqueador de DNS.`,
    },
    results: {
      not_exposed: "Não está mais exposto", missing: "Não existe no Home Assistant",
      unavailable: "Estava indisponível, então nada aconteceu", grant_failed: "A troca do código falhou", error: "Erro",
    },
    sent: (n) => `${n} ${n === 1 ? "dispositivo" : "dispositivos"}`, lastSent: (ago) => `Último envio aceito: ${ago}.`, noAnswer: "Não foi possível ler a conexão agora.",
    save: "Salvar", discard: "Descartar", saving: "Salvando…", changes: (n) => `${n} ${n === 1 ? "alteração" : "alterações"}`,
    leaving: (n) => `${n} ${n === 1 ? "sairá" : "sairão"} da Alexa, inclusive de grupos e rotinas`,
    missing: "Indisponível no Home Assistant agora", refusedRow: "A Alexa recusou este dispositivo. Detalhes no log.", duplicate: "Nome repetido: a Alexa pode se confundir",
    exposeShown: (n) => `Expor ${n} desta lista`, more: (n) => `Mostrar mais (${n})`,
    resend: "Reenviar tudo", emptyExposed: "Nada exposto ainda. Abra “Todos” para escolher.", empty: "Nenhum resultado.",
    s_ok: "Salvo e enviado. Aparece no app da Alexa em instantes, sem pedir busca.", s_not_needed: "Salvo.", s_standby: "Salvo. Passa a valer quando o YAML sair.",
    s_unavailable: "Salvo. Diga “Alexa, descobrir dispositivos”.",
    s_failed: "Salvo aqui. Ainda não chegou à Alexa, e a integração vai tentar de novo sozinha.", error: "Erro: ",
    s_needs_relink: "Salvo aqui, mas falta a Alexa autorizar o envio. Veja o aviso no topo.",
    notSent: (n) => `${n} não ${n === 1 ? "foi enviada" : "foram enviadas"}: indisponível no Home Assistant. Será enviada quando voltar.`,
    s_refused: "Salvo aqui.", r_refused: "Nada foi aceito.",
    refused: (n, names) => `A Alexa recusou ${n}: ${names}.`,
    r_not_needed: "Nada para enviar.", r_needs_relink: "Falta a Alexa autorizar o envio. Veja o aviso no topo.",
    r_ok: "Tudo reenviado à Alexa.", r_failed: "O envio falhou. A integração vai tentar de novo sozinha. Detalhes no log.",
    menu: "Menu", gone: "Não encontrados", goneRow: "Não encontrado no Home Assistant. Se foi apagado, você pode esquecê-lo.", forget: "Esquecer", undo: "Desfazer",
    forgetShown: (n) => `Esquecer ${n} desta lista`, forgetRow: "Será esquecido ao salvar, com o nome e o tipo.",
    forgetting: (n) => `${n} ${n === 1 ? "será esquecido" : "serão esquecidos"}, com nome e tipo`,
    kept: (n) => `${n} não ${n === 1 ? "foi esquecido e continua" : "foram esquecidos e continuam"} na lista.`,
    expose: "Expor",
  },
  en: {
    title: "Alexa", search: "Search by name, area or entity", exposed: "Exposed", all: "All",
    domains: "All types", others: "Others", name: "Name in Alexa", type: "Type", auto: "auto",
    standby: "On standby: YAML still answers Alexa. Check the list, remove the smart_home: section from YAML and restart Home Assistant.",
    nosync: "Automatic updates are off. After saving, say “Alexa, discover devices”.",
    relink: "Alexa has not authorized automatic updates yet. In the Alexa app, disable and enable the skill, signing in to Home Assistant. Then tap Resend all. This can empty groups and routines. If this notice stays, your Lambda may not be forwarding the authorization: see the Lambda guide in the HA2Alexa repository.",
    stopped: "Alexa stopped accepting updates. Tap Resend all. If it fails, see what to do in Settings → Repairs.",
    pending: (n) => `${n} ${n === 1 ? "change has" : "changes have"} not reached Alexa yet. It will be tried again automatically.`,
    new: "New", ignore: "Ignore", ignoreRow: "Leaves this tab when you save. It stays in All.",
    ignoreShown: (n) => `Ignore ${n} from this list`, noDevice: "No device",
    ignoring: (n) => `${n} will be ignored, but ${n === 1 ? "stays" : "stay"} in All`,
    connection: "Connection", guide: "See the guide", commands: "Last commands",
    commandsNote: "In memory only: gone when Home Assistant restarts.",
    noCommands: "No commands since Home Assistant started. Ask Alexa for something.",
    c_incoming: "Alexa → Home Assistant", c_authorization: "Alexa's authorization", c_outgoing: "Home Assistant → Alexa",
    c_standby: "On standby: YAML still answers Alexa.",
    incoming: {
      ok: "Requests from Alexa are arriving.",
      quiet: "Nothing has arrived for over a day. Ask Alexa for something to check.",
      never: "No request has arrived yet. If Alexa does not respond, the problem is before this point: the skill, the Lambda or the external access to Home Assistant.",
    },
    authorization: {
      ok: "Received and accepted.",
      no_credentials: "Optional. Without a client ID and secret voice works, but Alexa is not told about changes. Fill them in under Reconfigure, in the integration's menu.",
      stopped: "Alexa stopped accepting updates. Tap Resend all. If it fails, see Settings → Repairs.",
      exchange_failed: "Alexa's code arrived, but exchanging it for the authorization failed. Check the client ID and secret under Reconfigure, and that api.amazon.com is allowed. Then disable and enable the skill.",
      not_received: "Requests arrive, but the authorization never did. Disable and enable the skill in the Alexa app, which can empty groups and routines. If this stays, your Lambda may not be forwarding AcceptGrant.",
      never: "Arrives when the skill is enabled in the Alexa app.",
    },
    outgoing: {
      ok: "Every change has arrived.", idle: "No update recorded yet. Tap Resend all to test.",
      no_credentials: "Off. After changing something, say “Alexa, discover devices”.",
      waiting: "Waiting for Alexa's authorization.",
      pending: (n) => `${n} ${n === 1 ? "change" : "changes"} waiting. It will be tried again automatically.`,
      unreachable: (n) => `${n} ${n === 1 ? "change" : "changes"} waiting: Alexa could not be reached. Check that api.amazonalexa.com is allowed in the firewall and DNS blocker.`,
      no_token: (n) => `${n} ${n === 1 ? "change" : "changes"} waiting: the authorization could not be renewed. Check that api.amazon.com is allowed in the firewall and DNS blocker.`,
    },
    results: {
      not_exposed: "No longer exposed", missing: "Does not exist in Home Assistant",
      unavailable: "Was unavailable, so nothing happened", grant_failed: "Exchanging the code failed", error: "Error",
    },
    sent: (n) => `${n} ${n === 1 ? "device" : "devices"}`, lastSent: (ago) => `Last accepted update: ${ago}.`, noAnswer: "The connection could not be read right now.",
    save: "Save", discard: "Discard", saving: "Saving…", changes: (n) => `${n} ${n === 1 ? "change" : "changes"}`,
    leaving: (n) => `${n} will leave Alexa, including groups and routines`,
    missing: "Not available in Home Assistant right now", refusedRow: "Alexa refused this device. Details in the log.", duplicate: "Repeated name: Alexa may get confused",
    exposeShown: (n) => `Expose ${n} from this list`, more: (n) => `Show more (${n})`,
    resend: "Resend all", emptyExposed: "Nothing exposed yet. Open “All” to choose.", empty: "No results.",
    s_ok: "Saved and sent. It shows up in the Alexa app shortly, no discovery needed.", s_not_needed: "Saved.", s_standby: "Saved. Takes effect once YAML is removed.",
    s_unavailable: "Saved. Say “Alexa, discover devices”.",
    s_failed: "Saved here. It has not reached Alexa yet and will be sent again automatically.", error: "Error: ",
    s_needs_relink: "Saved here, but Alexa has not authorized updates yet. See the notice at the top.",
    notSent: (n) => `${n} not sent: unavailable in Home Assistant. It will be sent once back.`,
    s_refused: "Saved here.", r_refused: "Nothing was accepted.",
    refused: (n, names) => `Alexa refused ${n}: ${names}.`,
    r_not_needed: "Nothing to send.", r_needs_relink: "Alexa has not authorized updates yet. See the notice at the top.",
    r_ok: "Everything was sent to Alexa again.", r_failed: "Sending failed. It will be tried again automatically. Details in the log.",
    menu: "Menu", gone: "Not found", goneRow: "Not found in Home Assistant. If it was deleted, you can forget it.", forget: "Forget", undo: "Undo",
    forgetShown: (n) => `Forget ${n} from this list`, forgetRow: "Will be forgotten when you save, with its name and type.",
    forgetting: (n) => `${n} will be forgotten, with name and type`,
    kept: (n) => `${n} ${n === 1 ? "was" : "were"} not forgotten and ${n === 1 ? "stays" : "stay"} on the list.`,
    expose: "Expose",
  },
};
const TYPES_PT = {
  ACTIVITY_TRIGGER: "Atividade", AIR_CONDITIONER: "Ar-condicionado", AIR_FRESHENER: "Aromatizador",
  AIR_PURIFIER: "Purificador de ar", AUTO_ACCESSORY: "Acessório de carro", CAMERA: "Câmera",
  CHRISTMAS_TREE: "Árvore de Natal", COFFEE_MAKER: "Cafeteira", COMPUTER: "Computador",
  CONTACT_SENSOR: "Sensor de contato", DOOR: "Porta", DOORBELL: "Campainha", EXTERIOR_BLIND: "Persiana externa",
  FAN: "Ventilador", GAME_CONSOLE: "Videogame", GARAGE_DOOR: "Portão de garagem", HEADPHONES: "Fones de ouvido",
  HUB: "Hub", HUMIDITY_SENSOR: "Sensor de umidade", INTERIOR_BLIND: "Persiana interna", LAPTOP: "Notebook",
  LIGHT: "Luz", MICROWAVE: "Micro-ondas", MOBILE_PHONE: "Celular", MOTION_SENSOR: "Sensor de movimento",
  MUSIC_SYSTEM: "Sistema de som", NETWORK_HARDWARE: "Equipamento de rede", OTHER: "Outro", OVEN: "Forno",
  PHONE: "Telefone", PRINTER: "Impressora", REMOTE: "Controle remoto", ROUTER: "Roteador", SCENE_TRIGGER: "Cena",
  SCREEN: "Tela", SECURITY_PANEL: "Painel de alarme", SECURITY_SYSTEM: "Sistema de segurança",
  SLOW_COOKER: "Panela elétrica", SMARTLOCK: "Fechadura", SMARTPLUG: "Tomada", SPEAKER: "Alto-falante",
  STREAMING_DEVICE: "Streaming", SWITCH: "Interruptor", TABLET: "Tablet", TEMPERATURE_SENSOR: "Sensor de temperatura",
  THERMOSTAT: "Termostato", TV: "TV", VACUUM_CLEANER: "Aspirador", WATER_HEATER: "Aquecedor de água",
  WEARABLE: "Vestível",
};
/* [pt, en] per domain. COMMON is what people usually control by voice, in order. */
const DOMAINS = {
  switch: ["Interruptores", "Switches"], light: ["Luzes", "Lights"], climate: ["Ar-condicionado e clima", "Climate"],
  fan: ["Ventiladores", "Fans"], cover: ["Persianas e portões", "Covers"], media_player: ["TVs e som", "Media players"],
  lock: ["Fechaduras", "Locks"], vacuum: ["Aspiradores", "Vacuums"], scene: ["Cenas", "Scenes"], script: ["Scripts", "Scripts"],
  input_boolean: ["Modos (input_boolean)", "Toggles (input_boolean)"],
  alarm_control_panel: ["Alarmes", "Alarms"], alert: ["Alertas", "Alerts"], automation: ["Automações", "Automations"],
  binary_sensor: ["Sensores binários", "Binary sensors"], button: ["Botões", "Buttons"], camera: ["Câmeras", "Cameras"],
  event: ["Eventos", "Events"], group: ["Grupos", "Groups"], humidifier: ["Umidificadores", "Humidifiers"],
  image_processing: ["Processamento de imagem", "Image processing"], input_button: ["Botões virtuais", "Virtual buttons"],
  input_number: ["Números virtuais", "Virtual numbers"], number: ["Números", "Numbers"], remote: ["Controles remotos", "Remotes"],
  sensor: ["Sensores", "Sensors"], timer: ["Timers", "Timers"], valve: ["Válvulas", "Valves"],
  water_heater: ["Aquecedores de água", "Water heaters"],
};
const COMMON = Object.keys(DOMAINS).slice(0, 11);
const domainOf = (e) => e.entity_id.split(".")[0];
/* Alexa's actions in Portuguese. Other languages show the name, split into words. */
const ACTIONS_PT = {
  TurnOn: "Ligar", TurnOff: "Desligar", SetBrightness: "Mudar o brilho", AdjustBrightness: "Ajustar o brilho",
  SetColor: "Mudar a cor", SetColorTemperature: "Mudar o tom da luz", IncreaseColorTemperature: "Luz mais fria",
  DecreaseColorTemperature: "Luz mais quente", SetTargetTemperature: "Mudar a temperatura",
  AdjustTargetTemperature: "Ajustar a temperatura", SetThermostatMode: "Mudar o modo", Lock: "Trancar", Unlock: "Destrancar",
  Activate: "Ativar", Deactivate: "Desativar", SetPercentage: "Mudar a porcentagem", AdjustPercentage: "Ajustar a porcentagem",
  SetRangeValue: "Mudar o nível", AdjustRangeValue: "Ajustar o nível", SetMode: "Mudar o modo", AdjustMode: "Ajustar o modo",
  SetVolume: "Mudar o volume", AdjustVolume: "Ajustar o volume", SetMute: "Mudo", Play: "Reproduzir", Pause: "Pausar",
  Stop: "Parar", Next: "Próxima", Previous: "Anterior", SelectInput: "Trocar a entrada", ChangeChannel: "Trocar o canal",
  Arm: "Armar", Disarm: "Desarmar", Discover: "Descobrir dispositivos", AcceptGrant: "Autorizar os avisos",
};
const GUIDE = "https://github.com/rascalhia/ha-2-alexa/blob/main/docs/";
const GOOD = ["ok"];
const NEUTRAL = ["idle", "no_credentials", "waiting"];
const PAGE = 100;
const STATUS_INTERVAL = 10000;
const RELOAD_DELAY = 2000;
const plain = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...kids.filter((k) => k != null));
  return node;
};

const CSS = `
:host{display:block;min-height:100vh;background:var(--primary-background-color);color:var(--primary-text-color);
  font-family:var(--ha-font-family-body,Roboto,sans-serif);--b:color-mix(in srgb,var(--primary-text-color) 24%,transparent);
  --field:color-mix(in srgb,var(--primary-text-color) 6%,var(--card-background-color))}
*{box-sizing:border-box} [hidden]{display:none!important}
header{position:sticky;top:0;z-index:2;background:var(--app-header-background-color,var(--primary-color));
  color:var(--app-header-text-color,#fff);display:flex;align-items:center;gap:8px;min-height:56px;padding:0 12px}
header h1{font-size:20px;font-weight:400;margin:0;flex:1}
button,input,select{font:inherit;color:inherit}
button{cursor:pointer;border:0;border-radius:8px;min-height:40px;padding:0 14px;background:none}
button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
header button:focus-visible{outline-color:currentColor}
.icon{padding:8px;min-width:40px} .icon svg{display:block;width:24px;height:24px;fill:currentColor}
main{max-width:960px;margin:0 auto;padding:12px 12px 120px}
.note{border-left:4px solid var(--warning-color,#ffa600);background:var(--card-background-color);padding:10px 12px;
  border-radius:4px;margin-bottom:12px;line-height:1.4}
.tools{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:8px}
.tools input{flex:1 1 220px} .tools select{flex:1 1 220px}
input[type=text],input[type=search],select{min-width:0;height:44px;padding:0 12px;border:1px solid var(--b);
  border-radius:8px;background:var(--field);font-size:16px}
option{background:var(--card-background-color);color:var(--primary-text-color)}
.tabs{display:flex;gap:4px;align-items:center;margin-bottom:8px;flex-wrap:wrap}
.strip{display:flex;gap:4px;min-width:0;max-width:100%;overflow-x:auto;scrollbar-width:none}
.strip button{flex:none;white-space:nowrap} .strip button:focus-visible{outline-offset:-2px}
.tabs [aria-selected=true]{color:var(--primary-color);box-shadow:inset 0 -2px var(--primary-color);border-radius:0}
.tabs .bulk{margin-left:auto;color:var(--primary-color)}
.list{background:var(--card-background-color);border-radius:12px;border:1px solid var(--b);overflow:hidden}
.row{display:grid;grid-template-columns:44px minmax(0,1fr);gap:4px 10px;padding:10px 12px;align-items:center}
.row+.row{border-top:1px solid var(--b)}
.who{overflow-wrap:anywhere;cursor:pointer} .who small{display:block;color:var(--secondary-text-color);font-size:12px;margin-top:2px}
.edit{grid-column:2;display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:8px}
.warn{grid-column:2;color:var(--error-color,#db4437);font-size:13px}
.gone{grid-column:2;display:flex;align-items:center;gap:8px;color:var(--secondary-text-color);font-size:13px}
.gone span{flex:1} .gone button{color:var(--primary-color)}
.compact{grid-template-columns:44px minmax(0,1fr) auto} .compact .gone{grid-area:1/3}
.sw{appearance:none;width:44px;height:26px;border-radius:13px;background:var(--disabled-text-color,#999);margin:0;
  position:relative;cursor:pointer;transition:background .15s}
.sw::after{content:"";position:absolute;top:3px;left:3px;width:20px;height:20px;border-radius:50%;background:#fff;transition:left .15s}
.sw:checked{background:var(--primary-color)} .sw:checked::after{left:21px}
.empty{padding:32px 16px;text-align:center;color:var(--secondary-text-color)}
.conn{display:grid;grid-template-columns:24px minmax(0,1fr) auto;gap:4px 10px;padding:12px;align-items:start;line-height:1.4}
.conn+.conn{border-top:1px solid var(--b)} .conn svg{width:22px;height:22px;fill:var(--secondary-text-color)}
.conn .good{fill:var(--success-color,#43a047)} .conn .bad{fill:var(--warning-color,#ffa600)}
.conn div{overflow-wrap:anywhere} .conn small{display:block;color:var(--secondary-text-color);font-size:13px;margin-top:2px}
.conn time{color:var(--secondary-text-color);font-size:12px;white-space:nowrap;padding-top:2px}
.conn a{color:var(--primary-color)}
.sub{margin:20px 4px 8px} .sub h2{font-size:16px;font-weight:500;margin:0} .sub small{color:var(--secondary-text-color)}
.more{display:block;margin:12px auto;color:var(--primary-color)}
.bar{position:fixed;z-index:3;bottom:16px;left:50%;transform:translateX(-50%);width:min(560px,calc(100% - 24px));
  background:var(--card-background-color);border:1px solid var(--b);border-radius:12px;padding:10px 12px;
  box-shadow:0 4px 16px rgba(0,0,0,.35);display:flex;align-items:center;gap:8px}
.bar .msg{flex:1;line-height:1.3} .bar small{display:block;color:var(--error-color,#db4437)}
.bar .calm{color:var(--secondary-text-color)}
.group{font-size:14px;font-weight:500;margin:0;padding:12px 12px 4px} .row+.group{border-top:1px solid var(--b)}
.primary{background:var(--primary-color);color:var(--text-primary-color,#fff)}
@media(max-width:520px){.strip button{padding:0 10px}.edit{grid-template-columns:minmax(0,1fr)}}
@media(min-width:760px){.row.on{grid-template-columns:44px minmax(0,1fr) minmax(0,1.3fr)}.row.on .edit{grid-column:3}
  .row.on .warn,.row.on .gone{grid-column:3}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
`;

class HA2AlexaPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._draft = new Map(); // entity_id -> {expose, name, category, forget, ignore}
    this._tab = "exposed";
    this._limit = PAGE;
    this._query = "";
    this._domain = "";
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._start();
  }

  _start() {
    this._pt = (this._hass.language || "en").startsWith("pt");
    this.t = TEXT[this._pt ? "pt" : "en"];
    const t = this.t;
    const icon = (path, label, onclick) => {
      const b = el("button", { className: "icon", title: label, onclick });
      b.setAttribute("aria-label", label);
      b.innerHTML = `<svg viewBox="0 0 24 24"><path d="${path}"/></svg>`;
      return b;
    };
    this.$resend = el("button", { textContent: t.resend, hidden: true, onclick: () => this._resend() });
    this.$note = el("div", { className: "note", hidden: true });
    this.$search = el("input", { type: "search", placeholder: t.search, oninput: (e) => this._filter({ _query: plain(e.target.value) }) });
    this.$search.setAttribute("aria-label", t.search);
    this.$domain = el("select", { onchange: (e) => this._filter({ _domain: e.target.value }) });
    this.$domain.setAttribute("aria-label", t.domains);
    this.$tabs = {};
    const strip = el("div", { className: "strip" });
    strip.setAttribute("role", "tablist");
    for (const key of ["exposed", "new", "all", "connection", "gone"]) {
      this.$tabs[key] = el("button", { onclick: () => this._filter({ _tab: key }) });
      this.$tabs[key].setAttribute("role", "tab");
      strip.append(this.$tabs[key]);
    }
    this.$bulk = el("button", { className: "bulk", onclick: () => this._bulk() });
    const tabs = el("div", { className: "tabs" }, strip, this.$bulk);
    this.$list = el("div", { className: "list" });
    this.$conn = el("div", { hidden: true });
    this.$tools = el("div", { className: "tools" }, this.$search, this.$domain);
    this.$more = el("button", { className: "more", onclick: () => { this._limit += PAGE; this._render(); } });
    this.$msg = el("div", { className: "msg" });
    this.$msg.setAttribute("role", "status");
    this.$discard = el("button", { textContent: t.discard, onclick: () => { this._draft.clear(); this._render(); } });
    this.$save = el("button", { className: "primary", textContent: t.save, onclick: () => this._save() });
    this.$bar = el("div", { className: "bar", hidden: true }, this.$msg, this.$discard, this.$save);
    this.shadowRoot.append(
      el("style", { textContent: CSS }),
      el("header", {},
        icon("M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z", t.menu, () =>
          this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }))),
        el("h1", { textContent: t.title }), this.$resend),
      el("main", {}, this.$note, this.$tools, tabs, this.$list, this.$more, this.$conn),
      this.$bar,
    );
    this._subscribe();
    this._load();
  }

  connectedCallback() {
    this._onVisible = () => { if (!document.hidden) this._resume(); };
    document.addEventListener("visibilitychange", this._onVisible);
    this._subscribe();
    if (this._loaded) this._resume();
  }

  disconnectedCallback() {
    this._unsubscribe?.();
    clearTimeout(this._reload);
    document.removeEventListener("visibilitychange", this._onVisible);
    clearTimeout(this._poll);
    clearTimeout(this._connPoll);
  }

  /* Entities come and go while the panel is open, and all at once when Home Assistant restarts. */
  _subscribe() {
    if (!this._hass || !this.isConnected || this._unsubscribe) return;
    const { connection } = this._hass;
    const ready = () => this._changed();
    connection.addEventListener("ready", ready);
    const events = connection.subscribeEvents(({ data }) => {
      if (data.action !== "update" || data.old_entity_id) this._changed();
    }, "entity_registry_updated");
    events.catch(() => {}); // without it, the list is still refreshed on return
    this._unsubscribe = () => {
      connection.removeEventListener("ready", ready);
      events.then((stop) => stop()).catch(() => {});
      this._unsubscribe = null;
    };
  }

  /* A device brings several entities, whose states show up a moment later. */
  _changed(delay = RELOAD_DELAY) {
    this._stale = true;
    clearTimeout(this._reload);
    this._reload = setTimeout(async () => {
      if (document.hidden) return; // resumes when the page is shown again
      if (this._editing()) return this._changed(STATUS_INTERVAL);
      this._stale = false;
      if (!(await this._load(true)) && this.isConnected) this._changed(STATUS_INTERVAL);
    }, delay);
  }

  _editing() {
    return this._busy || this._draft.size > 0 || Boolean(this.shadowRoot.activeElement?.matches("input[type=text], select"));
  }

  /* Phones keep the page alive for days: refresh on return, but never over an edit. */
  _resume() {
    if (!this._loaded || this._busy) return;
    if (this._tab === "connection") this._loadConnection();
    if (!this._editing()) this._load(true);
    else {
      this._checkStatus();
      if (this._stale) this._changed();
    }
  }

  async _load(quiet = false) {
    let data;
    try {
      data = await this._hass.callWS({ type: "ha2alexa/list" });
    } catch (err) {
      if (quiet) this._schedule();
      else this._toast(this.t.error + (err.message || err));
      return false;
    }
    // Something may have been edited while the answer was on its way
    if (quiet && this._editing()) {
      this._changed(STATUS_INTERVAL);
      return true;
    }
    this._stale = false;
    this._data = data;
    const { entities, categories } = data;
    this._byId = new Map(entities.map((e) => [e.entity_id, e]));
    this._showStatus(this._data);
    this._types = categories.map((c) => [c, this._typeLabel(c)]).sort((a, b) => a[1].localeCompare(b[1]));
    // The backend sorts by name; keep that, with the usual voice targets first
    const rest = (e) => !COMMON.includes(domainOf(e));
    entities.sort((a, b) => rest(a) - rest(b));
    if (!this._loaded && !entities.some((e) => e.expose)) this._tab = "all";
    if (this._tab === "gone" && !entities.some((e) => e.gone)) this._tab = "all";
    if (this._tab === "new" && !entities.some((e) => e.new)) this._tab = "exposed";
    this._loaded = true;
    this._render();
    return true;
  }

  _showStatus({ standby, can_sync, needs_relink, updates_stopped, pending, refused }) {
    const t = this.t;
    const text = standby ? t.standby : needs_relink ? t.relink : updates_stopped ? t.stopped : !can_sync ? t.nosync : pending ? t.pending(pending) : "";
    this._noteText = text;
    this.$note.hidden = !text || this._tab === "connection"; // which says it better
    if (this.$note.textContent !== text) this.$note.textContent = text;
    this.$resend.hidden = standby || !can_sync;
    this._refused = refused;
    // These notices can go away without anyone touching the panel
    this._waiting = !standby && can_sync && Boolean(text);
    this._schedule();
  }

  _schedule() {
    clearTimeout(this._poll);
    if (this._waiting && this.isConnected) this._poll = setTimeout(() => this._checkStatus(), STATUS_INTERVAL);
  }

  /* Touches only the notice and the warnings, so nothing being edited is lost. */
  async _checkStatus() {
    if (document.hidden) return; // resumes when the page is shown again
    const data = this._data;
    let status;
    try {
      status = await this._hass.callWS({ type: "ha2alexa/status" });
    } catch {
      return this._schedule(); // reconnecting
    }
    if (data !== this._data) return; // a full load finished meanwhile
    for (const id of this._refused) if (!status.refused.includes(id) && this._byId.has(id)) this._byId.get(id).refused = false;
    for (const id of status.refused) if (this._byId.has(id)) this._byId.get(id).refused = true;
    this._showStatus(status);
    this._refresh();
  }

  _typeLabel(c) {
    return (this._pt && TYPES_PT[c]) || c[0] + c.slice(1).toLowerCase().replaceAll("_", " ");
  }

  _value(e) {
    return this._draft.get(e.entity_id) || { expose: e.expose, name: e.name, category: e.category };
  }

  _set(e, change) {
    const next = { ...this._value(e), ...change };
    const same = !next.forget && !next.ignore && next.expose === e.expose && next.name.trim() === e.name && next.category === e.category;
    if (same) this._draft.delete(e.entity_id);
    else this._draft.set(e.entity_id, next);
  }

  /* Like any other change, it only happens on save and can be undone until then. */
  _forget(e, on) {
    if (on) this._draft.set(e.entity_id, { ...this._value(e), expose: false, forget: true });
    else this._draft.delete(e.entity_id);
  }

  /* Not the same as forgetting: the entity exists, it just stops being announced. */
  _ignore(e, on) {
    if (on) this._draft.set(e.entity_id, { ...this._value(e), expose: false, ignore: true });
    else this._draft.delete(e.entity_id);
  }

  _filter(change) {
    const entering = change._tab === "connection" && this._tab !== "connection";
    Object.assign(this, change);
    this._limit = PAGE;
    this._render();
    if (change._tab) this.$tabs[change._tab].scrollIntoView({ block: "nearest", inline: "nearest" });
    if (entering) {
      this.$conn.replaceChildren();
      this._loadConnection();
    }
  }

  async _loadConnection() {
    clearTimeout(this._connPoll);
    if (this._tab !== "connection" || document.hidden) return;
    let info;
    try {
      info = await this._hass.callWS({ type: "ha2alexa/connection" });
    } catch {
      info = null; // reconnecting: keep what is shown and try again
    }
    if (this._tab !== "connection" || !this.isConnected) return;
    if (info) this._renderConnection(info);
    else if (!this.$conn.childElementCount) this.$conn.append(el("div", { className: "empty", textContent: this.t.noAnswer }));
    clearTimeout(this._connPoll);
    this._connPoll = setTimeout(() => this._loadConnection(), STATUS_INTERVAL);
  }

  _renderConnection(info) {
    const t = this.t;
    const checks = ["incoming", "authorization", "outgoing"].map((part) => {
      const { state, at, pending } = info[part];
      const text = info.standby ? t.c_standby : t[part][state];
      const kind = info.standby || NEUTRAL.includes(state) || (part === "authorization" && state === "never") ? "" : GOOD.includes(state) ? "good" : "bad";
      const detail = el("small", { textContent: typeof text === "function" ? text(pending) : text });
      const node = el("div", {}, t["c_" + part], detail);
      if (!info.standby && ["incoming.never", "authorization.not_received", "authorization.exchange_failed"].includes(`${part}.${state}`)) {
        detail.append(" ", el("a", { href: GUIDE + (this._pt ? "setup.pt-BR.md" : "setup.md"), target: "_blank", rel: "noreferrer", textContent: t.guide }));
      }
      // Beside a warning, the time of the last success would read as that of the failure
      const late = part === "outgoing" && kind !== "good" && at;
      if (late) detail.append(" ", t.lastSent(this._ago(at)));
      return this._connRow(kind, node, at && this._ago(at), late ? null : at);
    });
    const commands = info.commands.map((c) => {
      const action = (this._pt && ACTIONS_PT[c.action]) || (c.action || "?").replace(/(?<=[a-z])(?=[A-Z])/g, " ");
      const extra = c.result !== "ok" ? t.results[c.result] + (c.detail ? `: ${c.detail}` : "") : c.count != null ? t.sent(c.count) : "";
      const node = el("div", {}, c.name || action, el("small", { textContent: [c.name && action, extra].filter(Boolean).join(" · ") }));
      return this._connRow(c.result === "ok" ? "good" : "bad", node, this._clock(c.at), c.at);
    });
    this.$conn.replaceChildren(
      el("div", { className: "list" }, ...checks),
      el("div", { className: "sub" }, el("h2", { textContent: t.commands }), el("small", { textContent: t.commandsNote })),
      el("div", { className: "list" }, ...(commands.length ? commands : [el("div", { className: "empty", textContent: t.noCommands })])),
    );
  }

  _connRow(kind, node, when, at) {
    const paths = {
      good: "M9 16.2 4.8 12l-1.4 1.4L9 19 21 7l-1.4-1.4z",
      bad: "M1 21h22L12 2zm12-3h-2v-2h2zm0-4h-2v-4h2z",
      "": "M5 11h14v2H5z",
    };
    const mark = el("span");
    mark.innerHTML = `<svg viewBox="0 0 24 24" class="${kind}" aria-hidden="true"><path d="${paths[kind]}"/></svg>`;
    const time = at ? el("time", { dateTime: at, title: new Date(at).toLocaleString(this._hass.language), textContent: when }) : null;
    return el("div", { className: "conn" }, mark, node, time);
  }

  _ago(at) {
    const seconds = (new Date(at) - Date.now()) / 1000;
    const format = new Intl.RelativeTimeFormat(this._hass.language, { numeric: "auto", style: "short" });
    for (const [unit, size] of [["day", 86400], ["hour", 3600], ["minute", 60]]) {
      if (-seconds >= size) return format.format(Math.round(seconds / size), unit);
    }
    return format.format(0, "second");
  }

  _clock(at) {
    const date = new Date(at);
    const today = date.toDateString() === new Date().toDateString();
    return date.toLocaleString(this._hass.language, today ? { timeStyle: "short" } : { dateStyle: "short", timeStyle: "short" });
  }

  _inTab(e) {
    // Something just switched off stays visible until saved, so it can be undone
    if (this._tab === "exposed") return e.expose || this._value(e).expose;
    if (this._tab === "gone") return e.gone;
    if (this._tab === "new") return e.new;
    return !e.auxiliary || e.expose || Boolean(this._query);
  }

  /* Only the types present in the open tab, common ones first, each with its count. */
  _renderDomains() {
    const counts = new Map(this._domain ? [[this._domain, 0]] : []);
    for (const e of this._data.entities) {
      if (this._inTab(e)) counts.set(domainOf(e), (counts.get(domainOf(e)) || 0) + 1);
    }
    const key = JSON.stringify([...counts]);
    if (key === this._domainsKey) return;
    this._domainsKey = key;
    const label = (d) => DOMAINS[d]?.[this._pt ? 0 : 1] || d;
    const option = (d) => el("option", { value: d, textContent: `${label(d)} (${counts.get(d)})` });
    const others = [...counts.keys()].filter((d) => !COMMON.includes(d)).sort((a, b) => label(a).localeCompare(label(b)));
    this.$domain.replaceChildren(
      el("option", { value: "", textContent: this.t.domains }),
      ...COMMON.filter((d) => counts.has(d)).map(option),
      ...(others.length ? [el("optgroup", { label: this.t.others }, ...others.map(option))] : []),
    );
    this.$domain.value = this._domain;
  }

  _shown() {
    const shown = this._data.entities.filter((e) => {
      if (!this._inTab(e)) return false;
      if (this._domain && !e.entity_id.startsWith(this._domain + ".")) return false;
      return !this._query || plain([e.default_name, this._value(e).name, e.area || "", e.entity_id].join(" ")).includes(this._query);
    });
    if (this._tab !== "new") return shown;
    // Newest device first, with everything it brought together
    const latest = new Map();
    for (const e of shown) if (!(latest.get(e.device) > e.created)) latest.set(e.device, e.created);
    return shown.sort((a, b) => (a.device === b.device ? 0 : latest.get(b.device).localeCompare(latest.get(a.device)) || (a.device || "").localeCompare(b.device || "")));
  }

  _render() {
    if (!this._data) return;
    const t = this.t;
    const connection = this._tab === "connection";
    this.$conn.hidden = !connection;
    this.$tools.hidden = this.$list.hidden = connection;
    this.$note.hidden = !this._noteText || connection;
    this._renderDomains();
    const shown = connection ? [] : this._shown();
    const exposed = this._data.entities.filter((e) => this._value(e).expose).length;
    const gone = this._data.entities.filter((e) => e.gone).length;
    const fresh = this._data.entities.filter((e) => e.new).length;
    this.$tabs.gone.hidden = !gone;
    this.$tabs.new.hidden = !fresh;
    for (const [key, tab] of Object.entries(this.$tabs)) {
      tab.textContent = key === "exposed" ? `${t.exposed} (${exposed})` : key === "gone" ? `${t.gone} (${gone})` : key === "new" ? `${t.new} (${fresh})` : t[key];
      tab.setAttribute("aria-selected", key === this._tab);
    }
    const pending = connection ? 0 : this._pending().length;
    const forget = this._tab === "gone";
    const ignore = this._tab === "new";
    this.$bulk.hidden = !pending || !(forget || ignore || (this._tab === "all" && (this._query || this._domain)));
    this.$bulk.textContent = forget ? t.forgetShown(pending) : ignore ? t.ignoreShown(pending) : t.exposeShown(pending);
    this._warns = [];
    const rows = [];
    let group;
    for (const e of shown.slice(0, this._limit)) {
      if (ignore && e.device !== group) {
        group = e.device;
        rows.push(el("h2", { className: "group", textContent: group || t.noDevice }));
      }
      rows.push(this._row(e));
    }
    this.$list.replaceChildren(...rows);
    if (!shown.length) {
      const none = this._tab === "exposed" && !this._query && !this._domain;
      this.$list.append(el("div", { className: "empty", textContent: none ? t.emptyExposed : t.empty }));
    }
    this.$more.hidden = shown.length <= this._limit;
    this.$more.textContent = t.more(shown.length - this._limit);
    this._refresh();
  }

  _row(e) {
    const t = this.t;
    const v = this._value(e);
    const id = "x-" + e.entity_id;
    const toggle = el("input", { type: "checkbox", className: "sw", id, checked: v.expose, onchange: (ev) => {
      this._set(e, { expose: ev.target.checked, forget: false, ignore: false });
      this._render();
      this.shadowRoot.getElementById(id)?.focus();
    } });
    toggle.setAttribute("role", "switch");
    const who = el("label", { className: "who", htmlFor: id }, (e.gone && e.name) || e.default_name,
      el("small", { textContent: [e.area, e.entity_id].filter(Boolean).join(" · ") }));
    const fresh = this._tab === "new";
    if (fresh) who.lastChild.append(` · ${this._ago(e.created)}`);
    const row = el("div", { className: "row" + (v.expose ? " on" : "") }, toggle, who);
    if (v.expose) {
      const name = el("input", { type: "text", value: v.name, placeholder: e.default_name, maxLength: 128,
        oninput: (ev) => { this._set(e, { name: ev.target.value }); this._refresh(); } });
      name.setAttribute("aria-label", `${t.name}: ${e.default_name}`);
      const type = el("select", { onchange: (ev) => { this._set(e, { category: ev.target.value }); this._refresh(); } },
        el("option", { value: "", textContent: `${this._typeLabel(e.default_category)} (${t.auto})` }),
        ...this._types.map(([value, label]) => el("option", { value, textContent: label })));
      type.value = v.category;
      type.setAttribute("aria-label", `${t.type}: ${e.default_name}`);
      const warn = el("div", { className: "warn", hidden: true });
      this._warns.push([e, warn]);
      row.append(el("div", { className: "edit" }, name, type), warn);
    }
    if (e.gone || (fresh && !v.expose)) {
      const [done, action, apply] = e.gone ? [v.forget, t.forget, "_forget"] : [v.ignore, t.ignore, "_ignore"];
      const text = e.gone ? (done ? t.forgetRow : t.goneRow) : done ? t.ignoreRow : "";
      const button = el("button", { id: "f-" + e.entity_id, textContent: done ? t.undo : action, onclick: () => {
        this[apply](e, !done);
        this._render();
        this.shadowRoot.getElementById("f-" + e.entity_id)?.focus();
      } });
      button.setAttribute("aria-label", `${button.textContent}: ${e.name || e.default_name}`);
      row.append(el("div", { className: "gone" }, el("span", { textContent: text }), button));
      row.classList.toggle("compact", !text);
    }
    return row;
  }

  /* Updates counters and warnings without rebuilding inputs, so typing keeps focus. */
  _refresh() {
    const t = this.t;
    const names = new Map();
    const alexaName = (e) => plain(this._value(e).name || e.default_name);
    for (const e of this._data.entities) {
      if (this._value(e).expose) names.set(alexaName(e), (names.get(alexaName(e)) || 0) + 1);
    }
    for (const [e, node] of this._warns) {
      node.textContent = e.gone ? "" : !e.available ? t.missing : e.refused ? t.refusedRow : names.get(alexaName(e)) > 1 ? t.duplicate : "";
      node.hidden = !node.textContent;
    }
    const n = this._draft.size;
    if (n) {
      clearTimeout(this._timer);
      const leaving = [...this._draft].filter(([id, v]) => this._byId.get(id).expose && !v.expose).length;
      this.$msg.replaceChildren(t.changes(n));
      if (leaving) this.$msg.append(el("small", { textContent: t.leaving(leaving) }));
      const forgetting = [...this._draft.values()].filter((v) => v.forget).length;
      if (forgetting) this.$msg.append(el("small", { textContent: t.forgetting(forgetting) }));
      const ignoring = [...this._draft.values()].filter((v) => v.ignore).length;
      if (ignoring) this.$msg.append(el("small", { className: "calm", textContent: t.ignoring(ignoring) }));
      this.$bar.hidden = false;
    } else if (!this._toasting) this.$bar.hidden = true;
    this.$save.hidden = this.$discard.hidden = !n;
  }

  /* What the bulk button would change: exposes, forgets what is gone or ignores what is new. */
  _pending() {
    const forget = this._tab === "gone";
    if (this._tab === "new") return this._shown().filter((e) => !this._value(e).expose && !this._value(e).ignore);
    return this._shown().filter((e) => (forget ? !this._value(e).forget : !e.gone && !this._value(e).expose));
  }

  _bulk() {
    const forget = this._tab === "gone";
    const ignore = this._tab === "new";
    for (const e of this._pending()) forget ? this._forget(e, true) : ignore ? this._ignore(e, true) : this._set(e, { expose: true });
    this._render();
  }

  async _save() {
    if (this._busy) return;
    this._busy = this.$save.disabled = true;
    this.$save.textContent = this.t.saving;
    const sent = new Map(this._draft);
    try {
      const changes = {};
      const forgets = [];
      const ignores = [];
      for (const [id, { forget, ignore, ...change }] of sent) {
        if (forget) forgets.push(id);
        else if (ignore) ignores.push(id);
        else changes[id] = change;
      }
      const { sync, missing, kept } = await this._hass.callWS({ type: "ha2alexa/update", changes, forget: forgets, ignore: ignores });
      // Keep anything edited while the save was running
      for (const [id, v] of sent) if (this._draft.get(id) === v) this._draft.delete(id);
      await this._load();
      if (!this._draft.size) this._toast(this._result("s_", sync, missing, kept));
    } catch (err) {
      this.$msg.replaceChildren(this.t.error + (err.message || err));
    } finally {
      this._busy = this.$save.disabled = false;
      this.$save.textContent = this.t.save;
    }
  }

  /* Nothing was sent for missing entities, so never answer with a plain "sent". */
  _result(prefix, sync, missing, kept = []) {
    const parts = [this.t[prefix + sync] || this.t.r_failed];
    const refused = this._data.entities.filter((e) => e.refused).map((e) => e.name || e.default_name);
    if (refused.length && (sync === "ok" || sync === "refused")) {
      const names = refused.slice(0, 3).join(", ") + (refused.length > 3 ? "…" : "");
      parts.push(this.t.refused(refused.length, names));
    }
    if (missing.length && sync !== "standby") parts.push(this.t.notSent(missing.length));
    if (kept.length) parts.push(this.t.kept(kept.length));
    return parts.join(" ");
  }

  async _resend() {
    this.$resend.disabled = true;
    try {
      const { sync, missing } = await this._hass.callWS({ type: "ha2alexa/sync" });
      await this._load();
      this._toast(this._result("r_", sync, missing));
    } catch (err) {
      this._toast(this.t.error + (err.message || err));
    } finally {
      this.$resend.disabled = false;
    }
  }

  _toast(text) {
    this._toasting = true;
    this.$msg.replaceChildren(text);
    this.$save.hidden = this.$discard.hidden = true;
    this.$bar.hidden = false;
    clearTimeout(this._timer);
    this._timer = setTimeout(() => { this._toasting = false; this.$bar.hidden = !this._draft.size; }, 8000);
  }
}
if (!customElements.get("ha2alexa-panel")) customElements.define("ha2alexa-panel", HA2AlexaPanel);
