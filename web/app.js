/* =========================================================
   EuskoTransitAI — app.js
   Orriaren logika: APIari deitu (fetch) eta erantzunak txatean marraztu.

   APIa (api/zerbitzaria.py):
     GET  /api/egoera                → {mongo, eredua, bildumak: {izena: kopurua}}
     POST /api/galdera   {galdera}   → {mota: "erantzuna"|"baieztapena"|"ez_dagokio"|"errorea", ...}
     POST /api/baieztatu {id, bai}   → {mota: "eginda"|"ezeztatuta"|"errorea", ...}
   ========================================================= */

// ----- 1. HTML elementuak -----
const txata = document.getElementById("txata");
const formularioa = document.getElementById("formularioa");
const sarrera = document.getElementById("galdera");
const bidaliBotoia = formularioa.querySelector("button[type=submit]");
const egoeraDiv = document.getElementById("egoera");
const historiaDiv = document.getElementById("historia");


// ----- 2. APIarekin hitz egiteko funtzio laguntzaileak -----
async function apiGet(bidea) {
  const erantzuna = await fetch(bidea);
  if (!erantzuna.ok) throw new Error(`HTTP ${erantzuna.status}`);
  return erantzuna.json();
}

async function apiPost(bidea, datuak) {
  const erantzuna = await fetch(bidea, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datuak),
  });
  if (!erantzuna.ok) throw new Error(`HTTP ${erantzuna.status}`);
  return erantzuna.json();
}


// ----- 3. Elementu bat sortzeko laguntzailea -----
// sortu("div", "klasea", "testua") → <div class="klasea">testua</div>
function sortu(etiketa, klasea, testua) {
  const el = document.createElement(etiketa);
  if (klasea) el.className = klasea;
  if (testua !== undefined) el.textContent = testua;   // textContent: segurua (ez du HTMLrik exekutatzen)
  return el;
}

function beheraJoan() {
  txata.scrollTop = txata.scrollHeight;
}


// ----- 4. Alboko barra: egoera -----
async function kargatuEgoera() {
  try {
    const datuak = await apiGet("/api/egoera");

    egoeraDiv.innerHTML = "";
    const lerroa = sortu("div", "egoera__lerroa");
    lerroa.append(sortu("span", datuak.mongo ? "puntua puntua--ondo" : "puntua puntua--txarto"));
    lerroa.append(datuak.mongo ? "MongoDB konektatuta" : "MongoDB ez dago konektatuta");
    egoeraDiv.append(lerroa);
    egoeraDiv.append(sortu("div", "egoera__lerroa", `Eredua: ${datuak.eredua}`));

    // Bildumak lerro bakarrean: "6 bilduma · 130 geltoki · 6.350 bidaia"
    const b = datuak.bildumak || {};
    const kop = (n) => (n ?? 0).toLocaleString("es-ES");
    egoeraDiv.append(sortu("div", "egoera__lerroa egoera__arina",
      `${Object.keys(b).length} bilduma · ${kop(b.stations)} geltoki · ${kop(b.trips)} bidaia`));
  } catch (e) {
    egoeraDiv.textContent = "❌ Ezin da zerbitzariarekin konektatu";
  }
}


// ----- 5. Mezuak txatean -----
function gehituErabiltzailea(testua) {
  txata.append(sortu("div", "mezua mezua--erabiltzailea", testua));
  beheraJoan();
}

function gehituLaguntzailea(testua, klasea = "") {
  const mezua = sortu("div", `mezua mezua--laguntzailea ${klasea}`.trim(), testua);
  txata.append(mezua);
  beheraJoan();
  return mezua;
}

// Sortutako eragiketa (pipeline / iragazkia...) <details> zabalgarri batean
function eragiketaBlokea(eragiketa, xehetasuna) {
  const details = sortu("details", "eragiketa");
  const summary = sortu("summary", "", `${eragiketa.bilduma}.${eragiketa.operazioa}()`);
  if (xehetasuna) summary.append(sortu("span", "eragiketa__xehe", ` · ${xehetasuna}`));
  details.append(summary);

  const kodea = { ...eragiketa };
  delete kodea.azalpena;
  details.append(sortu("pre", "pipeline", JSON.stringify(kodea, null, 2)));
    if (eragiketa.operazioa === "aggregate") {
    const komandoa = `db.${eragiketa.bilduma}.aggregate(${JSON.stringify(eragiketa.pipeline, null, 2)})`
      .replace(/\{\s*"\$date":\s*"([^"]+)"\s*\}/g, 'ISODate("$1")');   // EJSON → mongosh
    const botoia = sortu("button", "botoia botoia--bigarrena", "📋 mongosh-erako kopiatu");
    botoia.addEventListener("click", async () => {
      await navigator.clipboard.writeText(komandoa);
      botoia.textContent = "✓ Kopiatuta";
    });
    details.append(botoia);
  }
  return details;
}
function popupa(testua, p) {
  const div = sortu("div", "", "");
  div.append(sortu("div", "", testua));
  const a = sortu("a", "", "Ireki Google Maps-en ↗");
  a.href = `https://www.google.com/maps/search/?api=1&query=${p.lat},${p.lon}`;
  a.target = "_blank";
  a.rel = "noopener";                       // segurtasuna: orri berriak ezin du gurea kontrolatu
  div.append(a);
  return div;
}

// ----- Mapa (Leaflet): erantzunean geltokiak badaude -----
function marraztuMapa(mezua, mapa) {
  const div = sortu("div", "mapa");
  mezua.append(div);

  const m = L.map(div, { scrollWheelZoom: false });           // gurpilarekin ez zoom (txatean scroll egiteko)
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap",
  }).addTo(m);

  const mugak = [];
  for (const p of mapa.puntuak) {
    const testua = p.distantzia_m != null
      ? `${p.izena} · ${(p.distantzia_m / 1000).toFixed(2)} km`
      : p.izena;
    L.circleMarker([p.lat, p.lon], { radius: 8, color: "#fff", weight: 2, fillColor: "#0F766E", fillOpacity: 1 })
      .addTo(m)
      .bindPopup(popupa(testua, p))                 // textContent → segurua
    mugak.push([p.lat, p.lon]);
  }

  // $geoNear bada: zentroa eta erradioaren zirkulua
  if (mapa.zentroa && mapa.erradioa_m) {
    L.circleMarker(mapa.zentroa, { radius: 9, color: "#fff", weight: 3, fillColor: "#16181D", fillOpacity: 1 }).addTo(m);
    const zirkulua = L.circle(mapa.zentroa, { radius: mapa.erradioa_m, color: "#0F766E", weight: 2, dashArray: "6 6", fillOpacity: 0.08 }).addTo(m);
    mugak.push(...[zirkulua.getBounds().getSouthWest(), zirkulua.getBounds().getNorthEast()]);
  }

  if (mugak.length === 1) m.setView(mugak[0], 15);
  else m.fitBounds(mugak, { padding: [30, 30] });               // puntu guztiak ikusteko zoom
}

// ----- 6. Erantzun motak marraztu -----
function marraztuErantzuna(d) {
  const mezua = gehituLaguntzailea(d.erantzuna);
  const llm = d.cache ? "⚡ cache" : `LLM ${(d.llm_ms / 1000).toFixed(1)} s`;
  mezua.append(eragiketaBlokea(d.eragiketa, `${d.kopurua} emaitza · ${d.denbora_ms} ms · ${llm}`));
  if (d.mapa) marraztuMapa(mezua, d.mapa);
}

function marraztuBaieztapena(d) {
  const txartela = gehituLaguntzailea("", "mezua--baieztapena");
  txartela.append(sortu("div", "baieztapena__izenburua", "⚠ Datuak aldatu behar dira — baieztatu mesedez"));
  txartela.append(sortu("p", "", `${d.aurreikuspena.azalpena} → ${d.aurreikuspena.kopurua} dokumentu`));
  txartela.append(sortu("pre", "pipeline", JSON.stringify(d.eragiketa, null, 2)));

  const botoiak = sortu("div", "baieztapena__botoiak");
  const bai = sortu("button", "botoia botoia--abisua", "Baieztatu");
  const ez = sortu("button", "botoia botoia--bigarrena", "Ezeztatu");
  bai.addEventListener("click", () => erantzunBaieztapena(d.id, true, txartela, botoiak));
  ez.addEventListener("click", () => erantzunBaieztapena(d.id, false, txartela, botoiak));
  botoiak.append(bai, ez);
  txartela.append(botoiak);
  beheraJoan();
  
}


// ----- Azken galderak (historia) -----
// localStorage-n gordeta: orria berriro kargatzean ere ikusten dira.
const HISTORIA_GAKOA = "euskotransit_historia";
const HISTORIA_MAX = 8;

function irakurriHistoria() {
  try { return JSON.parse(localStorage.getItem(HISTORIA_GAKOA)) || []; }
  catch { return []; }                     // localStorage ez badago edo hondatuta badago
}

function marraztuHistoria() {
  const historia = irakurriHistoria();
  historiaDiv.innerHTML = "";
  if (historia.length === 0) {
    historiaDiv.append(sortu("p", "historia__hutsik", "Oraindik ez dago galderarik."));
    return;
  }
  for (const galdera of historia) {
    const botoia = sortu("button", "historia__galdera", galdera);   // textContent → segurua
    botoia.title = galdera;
    botoia.addEventListener("click", () => {
      if (!sarrera.disabled) bidaliGaldera(galdera);
    });
    historiaDiv.append(botoia);
  }
}

function gehituHistoriara(galdera) {
  const historia = irakurriHistoria().filter((g) => g !== galdera);   // bikoiztuak kendu
  historia.unshift(galdera);                                           // berriena goian
  try { localStorage.setItem(HISTORIA_GAKOA, JSON.stringify(historia.slice(0, HISTORIA_MAX))); }
  catch { /* localStorage gabe: ez da gordetzen, baina txatak funtzionatzen du */ }
  marraztuHistoria();
}


// ----- 7. Galdera bidali -----
async function bidaliGaldera(galdera) {
  gehituHistoriara(galdera);
  gehituErabiltzailea(galdera);
  const kargatzen = gehituLaguntzailea("Pentsatzen...", "kargatzen");
  sarrera.disabled = true;
  bidaliBotoia.disabled = true;

  try {
    const d = await apiPost("/api/galdera", { galdera });
    kargatzen.remove();

    if (d.mota === "erantzuna") {
      marraztuErantzuna(d);
    } else if (d.mota === "baieztapena") {
      marraztuBaieztapena(d);
    } else if (d.mota === "ez_dagokio") {
      gehituLaguntzailea(d.mezua);
    } else {
      const errorea = gehituLaguntzailea(d.mezua || "Errore ezezaguna", "mezua--errorea");
      if (d.eragiketa) errorea.append(eragiketaBlokea(d.eragiketa));
    }
  } catch (e) {
    kargatzen.remove();
    gehituLaguntzailea(`Ezin da zerbitzariarekin konektatu (${e.message}).`, "mezua--errorea");
  } finally {
    sarrera.disabled = false;
    bidaliBotoia.disabled = false;
    sarrera.focus();
  }
}


// ----- 8. Aldaketa bat baieztatu edo ezeztatu -----
async function erantzunBaieztapena(id, bai, txartela, botoiak) {
  botoiak.remove();                       // ez bi aldiz klik egiteko
  const egoera = sortu("p", "baieztapena__emaitza", bai ? "Exekutatzen..." : "Ezeztatzen...");
  txartela.append(egoera);

  try {
    const d = await apiPost("/api/baieztatu", { id, bai });
    if (d.mota === "eginda") {
      egoera.textContent = `✓ Eginda: ${d.kopurua} dokumentu aldatu dira. Erregistroan gordeta.`;
      kargatuEgoera();                    // kopuruak eguneratu (adib. ezabatu ondoren)
    } else if (d.mota === "ezeztatuta") {
      egoera.textContent = "Ezeztatuta: ez da ezer aldatu.";
    } else {
      egoera.textContent = `Errorea: ${d.mezua}`;
    }
  } catch (e) {
    egoera.textContent = `Ezin da zerbitzariarekin konektatu (${e.message}).`;
  }
  beheraJoan();
}


// ----- 9. Gertaerak (events) -----
formularioa.addEventListener("submit", (e) => {
  e.preventDefault();                      // orria ez berriro kargatzeko
  const galdera = sarrera.value.trim();
  if (!galdera) return;
  sarrera.value = "";
  bidaliGaldera(galdera);
});

document.querySelectorAll(".adibidea").forEach((botoia) => {
  botoia.addEventListener("click", () => {
    if (!sarrera.disabled) bidaliGaldera(botoia.dataset.galdera);
  });
});

document.getElementById("berria").addEventListener("click", () => {
  txata.innerHTML = "";                    // txata hustu; historia mantentzen da
  sarrera.focus();
});

// Orria irekitzean
kargatuEgoera();
marraztuHistoria();