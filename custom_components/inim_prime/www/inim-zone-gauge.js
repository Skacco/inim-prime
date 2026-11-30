/*
 * inim-zone-gauge: the Prime/STUDIO "Tempo reale" bar for a zone terminal.
 *
 *   type: custom:inim-zone-gauge
 *   entity: sensor.terminali_vol_garage     # a "Terminali" resistance sensor
 *   name: Garage                           # optional
 *   max: 20                                # optional, top of the scale in kΩ
 *
 * The bands come from the sensor attributes (soglie_kohm, tipo_bilanciamento),
 * coloured like Prime/STUDIO: green standby, red/orange alarm, yellow tamper.
 * Served and registered by the inim_prime integration.
 */
const COLORS = {
  ok: "#1e8a1e",
  alarm: "#ee1c1c",
  alarm2: "#ff6633",
  tamper: "#f2e600",
  unknown: "#9e9e9e",
};

const STATE_LABELS = {
  riposo: "Riposo",
  allarme: "Allarme",
  corto: "Corto",
  taglio: "Taglio",
  sabotaggio: "Sabotaggio",
  sconosciuto: "Sconosciuto",
};

const STATE_COLORS = {
  riposo: COLORS.ok,
  allarme: COLORS.alarm,
  corto: "#c9a800",
  taglio: "#c9a800",
  sabotaggio: "#c9a800",
};

// Bands for each balancing type: [from threshold index, colour]; index -1 = 0.
function bandsFor(type, t, max) {
  const edge = (i) => (i < 0 ? 0 : t[i]);
  let spec;
  switch (type) {
    case 1: // normally closed
      spec = [[-1, "ok"], [1, "alarm"]];
      break;
    case 3: // double balancing
      spec = [[-1, "tamper"], [0, "ok"], [1, "alarm"], [2, "tamper"]];
      break;
    case 4: // double zone
      spec = [[-1, "ok"], [0, "alarm"], [1, "alarm2"], [2, "alarm"], [3, "tamper"]];
      break;
    case 5: // double zone with EOL
      spec = [[-1, "tamper"], [0, "ok"], [1, "alarm"], [2, "alarm2"], [3, "alarm"], [4, "tamper"]];
      break;
    default:
      spec = [[-1, "unknown"]];
  }
  return spec.map(([i, color], n) => ({
    from: Math.min(edge(i), max),
    to: n + 1 < spec.length ? Math.min(edge(spec[n + 1][0]), max) : max,
    color: COLORS[color],
  }));
}

class InimZoneGauge extends HTMLElement {
  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Imposta 'entity' (un sensore del dispositivo Terminali)");
    }
    this._config = { max: 20, ...config };
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    const state = hass.states[this._config.entity];
    const key = state ? `${state.state}|${state.last_updated}` : "missing";
    if (key !== this._lastKey) {
      this._lastKey = key;
      this._render();
    }
  }

  getCardSize() {
    return 5;
  }

  static getStubConfig(hass) {
    const entity = Object.keys(hass.states).find(
      (id) => id.startsWith("sensor.") && Array.isArray(hass.states[id].attributes.soglie_kohm),
    );
    return { entity: entity || "" };
  }

  _render() {
    if (!this.shadowRoot || !this._config) return;
    const hass = this._hass;
    const stateObj = hass ? hass.states[this._config.entity] : undefined;
    if (!stateObj) {
      this.shadowRoot.innerHTML = `<ha-card><div class="warn">Entità non trovata: ${this._config.entity}</div></ha-card>${this._style()}`;
      return;
    }
    const a = stateObj.attributes;
    const max = Number(this._config.max) || 20;
    const t = Array.isArray(a.soglie_kohm) ? a.soglie_kohm.map(Number) : [];
    const value = parseFloat(stateObj.state);
    const hasValue = !Number.isNaN(value);
    // the device name ("Terminali") is prefixed by Home Assistant: drop it
    const name = this._config.name || (a.friendly_name || this._config.entity).replace(/^Terminali\s+/, "");

    // geometry
    const H = 260, top = 14, bottom = H - 14, barX = 62, barW = 26, scaleX = barX + barW + 4;
    const y = (k) => bottom - (Math.min(Math.max(k, 0), max) / max) * (bottom - top);

    let svg = "";
    for (const band of bandsFor(a.tipo_bilanciamento, t, max)) {
      if (band.to <= band.from) continue;
      svg += `<rect x="${barX}" y="${y(band.to)}" width="${barW}" height="${y(band.from) - y(band.to)}" fill="${band.color}"/>`;
    }
    svg += `<rect x="${barX}" y="${top}" width="${barW}" height="${bottom - top}" fill="none" stroke="var(--divider-color)"/>`;
    // scale: a tick per 0.5 kΩ, labels every 2.5
    for (let k = 0; k <= max + 1e-9; k += 0.5) {
      const major = Math.abs(k / 2.5 - Math.round(k / 2.5)) < 1e-9;
      svg += `<line x1="${scaleX}" x2="${scaleX + (major ? 12 : 7)}" y1="${y(k)}" y2="${y(k)}" stroke="var(--primary-text-color)" stroke-width="1"/>`;
      if (major) {
        svg += `<text x="${barX - 8}" y="${y(k) + 4}" text-anchor="end" class="axis">${k.toLocaleString("it-IT", { minimumFractionDigits: k % 1 ? 1 : 0 })}</text>`;
      }
    }
    // threshold arrows
    for (const k of t) {
      if (k > max) continue;
      svg += `<line x1="${scaleX + 16}" x2="${scaleX + 54}" y1="${y(k)}" y2="${y(k)}" stroke="var(--primary-text-color)"/>`;
      svg += `<path d="M${scaleX + 14},${y(k)} l7,-3.5 v7 z" fill="var(--primary-text-color)"/>`;
      svg += `<text x="${scaleX + 58}" y="${y(k) + 4}" class="thr">${k.toLocaleString("it-IT", { minimumFractionDigits: 1 })}</text>`;
    }
    // current value
    if (hasValue) {
      const over = value > max;
      const vy = y(value);
      svg += `<line x1="${barX - 6}" x2="${scaleX + 54}" y1="${vy}" y2="${vy}" stroke="var(--error-color, #db4437)" stroke-width="1.5"/>`;
      if (over) svg += `<path d="M${barX + barW / 2},${top - 9} l-5,7 h10 z" fill="var(--error-color, #db4437)"/>`;
    }

    const chip = (label, state) =>
      state
        ? `<div class="chip"><span class="dot" style="background:${STATE_COLORS[state] || COLORS.unknown}"></span>${label ? `${label}: ` : ""}<b>${STATE_LABELS[state] || state}</b></div>`
        : "";
    const double = a.zona_2 !== undefined;
    const chips = double
      ? chip(a.zona, a.stato) + chip(a.zona_2, a.stato_zona_2)
      : chip("", a.stato);

    this.shadowRoot.innerHTML = `
      <ha-card>
        <div class="head">
          <div class="name">${name}</div>
          <div class="sub">${[a.terminale, a.bilanciamento].filter(Boolean).join(" · ")}</div>
        </div>
        <div class="body">
          <svg viewBox="0 0 200 ${H}" class="gauge" role="img" aria-label="${name}: ${hasValue ? value : "?"} kΩ">
            <text x="${barX - 30}" y="10" text-anchor="middle" class="axis">kΩ</text>
            ${svg}
          </svg>
          <div class="side">
            <div class="value">${hasValue ? value.toLocaleString("it-IT", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—"}<span> kΩ</span></div>
            ${chips}
          </div>
        </div>
      </ha-card>${this._style()}`;
    this.shadowRoot.querySelector("ha-card").addEventListener("click", () => {
      const ev = new Event("hass-more-info", { bubbles: true, composed: true });
      ev.detail = { entityId: this._config.entity };
      this.dispatchEvent(ev);
    });
  }

  _style() {
    return `<style>
      ha-card { padding: 12px 16px 16px; cursor: pointer; }
      .head .name { font-size: 1.1em; font-weight: 500; }
      .head .sub { color: var(--secondary-text-color); font-size: 0.85em; margin-top: 2px; }
      .body { display: flex; align-items: center; gap: 12px; margin-top: 8px; }
      .gauge { width: 200px; max-width: 60%; flex: none; }
      .gauge text { font-family: var(--paper-font-body1_-_font-family, sans-serif); fill: var(--primary-text-color); }
      .gauge .axis { font-size: 10px; }
      .gauge .thr { font-size: 10px; fill: var(--error-color, #db4437); }
      .gauge .val { font-size: 10px; fill: var(--error-color, #db4437); }
      .side { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
      .value { font-size: 1.8em; font-weight: 300; }
      .value span { font-size: 0.5em; color: var(--secondary-text-color); }
      .chip { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 6px; font-size: 0.9em; }
      .chip .dot { align-self: center; }
      .dot { width: 10px; height: 10px; border-radius: 50%; flex: none; }
      .warn { padding: 8px; color: var(--error-color); }
    </style>`;
  }
}

if (!customElements.get("inim-zone-gauge")) {
  customElements.define("inim-zone-gauge", InimZoneGauge);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "inim-zone-gauge",
    name: "Inim – Terminale (tempo reale)",
    description: "Resistenza del terminale con le fasce di Prime/STUDIO",
  });
}
