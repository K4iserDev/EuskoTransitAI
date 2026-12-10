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
const bildumakDiv = document.getElementById("bildumak");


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


// ----- 4. Alboko barra: egoera eta bildumak -----
async function kargatuEgoera() {
  try {
    const datuak = await apiGet("/api/egoera");

    egoeraDiv.innerHTML = "";
    const lerroa = sortu("div", "egoera__lerroa");
    lerroa.append(sortu("span", datuak.mongo ? "puntua puntua--ondo" : "puntua puntua--txarto"));
    lerroa.append(datuak.mongo ? "MongoDB konektatuta" : "MongoDB ez dago konektatuta");
    egoeraDiv.append(lerroa);
    egoeraDiv.append(sortu("div", "egoera__lerroa", `Eredua: ${datuak.eredua}`));

    bildumakDiv.innerHTML = "";
    for (const [izena, kopurua] of Object.entries(datuak.bildumak || {})) {
      const txartela = sortu("div", "bilduma");
      txartela.append(sortu("div", "bilduma__izena", izena));
      txartela.append(sortu("div", "bilduma__kopurua", kopurua.toLocaleString("es-ES")));
      bildumakDiv.append(txartela);
    }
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
  return details;
}


// ----- 6. Erantzun motak marraztu -----
function marraztuErantzuna(d) {
  const mezua = gehituLaguntzailea(d.erantzuna);
  const segundoak = (d.llm_ms / 1000).toFixed(1);
  mezua.append(eragiketaBlokea(d.eragiketa, `${d.kopurua} emaitza · ${d.denbora_ms} ms · LLM ${segundoak} s`));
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


// ----- 7. Galdera bidali -----
async function bidaliGaldera(galdera) {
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

document.getElementById("garbitu").addEventListener("click", () => {
  txata.innerHTML = "";
});

// Orria irekitzean
kargatuEgoera();