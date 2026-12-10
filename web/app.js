/* =========================================================
   EuskoTransitAI — app.js
   Orriaren logika: APIari deitu (fetch) eta erantzunak txatean marraztu.

   APIa (api/zerbitzaria.py):
     GET  /api/egoera                          → {mongo, eredua, bildumak: {izena: kopurua}}
     POST /api/galdera    {galdera}            → {mota: "erantzuna"|"baieztapena"|"ez_dagokio"|"errorea", ...}
     POST /api/baieztatu  {id, bai}            → {mota: "eginda"|"ezeztatuta"|"errorea", ...}
   ========================================================= */

// ----- 1. HTML elementuak -----
const txata = document.getElementById("txata");
const formularioa = document.getElementById("formularioa");
const sarrera = document.getElementById("galdera");
const egoeraDiv = document.getElementById("egoera");
const bildumakDiv = document.getElementById("bildumak");


// ----- 2. APIarekin hitz egiteko funtzio laguntzailea -----
async function apiPost(bidea, datuak) {
  const erantzuna = await fetch(bidea, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datuak),
  });
  return erantzuna.json();
}


// ----- 3. Alboko barra: egoera eta bildumak -----
async function kargatuEgoera() {
  // TODO:
  //  - fetch("/api/egoera") → .json()
  //  - egoeraDiv-en idatzi: MongoDB konektatuta / ez, eta eredua
  //  - bildumakDiv-en: txartel bat bilduma bakoitzeko (izena + kopurua)
}


// ----- 4. Mezuak txatean gehitu -----
function gehituMezua(mota, edukia) {
  // mota: "erabiltzailea" | "laguntzailea" | "baieztapena" | "errorea"
  const div = document.createElement("div");
  div.className = `mezua mezua--${mota}`;
  div.textContent = edukia;          // textContent: segurua (ez du HTMLrik exekutatzen)
  txata.appendChild(div);
  txata.scrollTop = txata.scrollHeight;   // beherantz joan
  return div;
}


// ----- 5. Galdera bidali -----
async function bidaliGaldera(galdera) {
  gehituMezua("erabiltzailea", galdera);
  const kargatzen = gehituMezua("laguntzailea", "Pentsatzen...");
  kargatzen.classList.add("kargatzen");

  const datuak = await apiPost("/api/galdera", { galdera });
  kargatzen.remove();

  // TODO: datuak.mota-ren arabera marraztu
  //  "erantzuna"   → erantzunaren testua + pipeline-a <details>/<pre> batean
  //  "baieztapena" → abisua + datuak.aurreikuspena + Baieztatu / Ezeztatu botoiak
  //  "ez_dagokio"  → datuak.mezua
  //  "errorea"     → datuak.mezua, errore-estiloarekin
  console.log(datuak);
}


// ----- 6. Aldaketa bat baieztatu edo ezeztatu -----
async function erantzunBaieztapena(id, bai, txartela) {
  // TODO:
  //  - apiPost("/api/baieztatu", { id, bai })
  //  - txarteleko botoiak kendu (ez bi aldiz klik egiteko)
  //  - emaitza erakutsi: "eginda" → zenbat dokumentu; "ezeztatuta" → ez da ezer aldatu
}


// ----- 7. Gertaerak (events) -----
formularioa.addEventListener("submit", (e) => {
  e.preventDefault();                  // orria ez berriro kargatzeko
  const galdera = sarrera.value.trim();
  if (!galdera) return;
  sarrera.value = "";
  bidaliGaldera(galdera);
});

document.querySelectorAll(".adibidea").forEach((botoia) => {
  botoia.addEventListener("click", () => bidaliGaldera(botoia.dataset.galdera));
});

document.getElementById("garbitu").addEventListener("click", () => {
  txata.innerHTML = "";
});

// Orria irekitzean
kargatuEgoera();