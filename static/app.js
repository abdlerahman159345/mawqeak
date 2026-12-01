// واجهة مَوقِعك: خريطة + طلب تحليل من الـ API + عرض النتيجة
const T = {
  ar: { brand:"مَوقِعك", title:"حلّل موقعك.. قبل ما تبدأ مشروعك",
    sub:"اختار مكان على الخريطة ونوع مشروعك، ومَوقِعك يحسب المنافسة والطلب من بيانات OpenStreetMap الحقيقية ويطلعلك تقرير وتوصية.",
    step1:"١. حدد الموقع", step2:"٢. نوع المشروع", step3:"٣. نصف قطر التحليل", search:"بحث",
    searchPh:"ابحث عن مكان (مثلا: طلخا)", clickHint:"أو اضغط على الخريطة لاختيار النقطة.", analyze:"حلّل الموقع",
    kComp:"منافسين", kNear:"أقرب منافس (م)", kTransit:"محطات مواصلات", kAttr:"أماكن جذب", kDemand:"درجة الطلب", kCompIdx:"مؤشر المنافسة",
    footer:"بيانات الخرائط © مساهمو OpenStreetMap · مشروع جامعي",
    pick:"اختار نقطة على الخريطة الأول", loading:"بنجمع البيانات من الخريطة... ممكن ياخد لحد دقيقة",
    busy:"سيرفر الخرائط مشغول دلوقتي، جرب تاني بعد شوية", fail:"حصل خطأ، جرب تاني", none:"مفيش نتائج",
    ok:"✔ المراجع تأكد إن كل الأرقام في التقرير مطابقة للبيانات", bad:"⚠ المراجع لقى أرقام مش مطابقة: ",
    cache:" (بيانات من الكاش)", other:"أماكن جذب", comp:"منافس" },
  en: { brand:"Mawqe'ak", title:"Analyze your location before you start",
    sub:"Pick a spot on the map and a business type. Mawqe'ak measures competition and demand from real OpenStreetMap data and gives you a report and a recommendation.",
    step1:"1. Choose location", step2:"2. Business type", step3:"3. Analysis radius", search:"Search",
    searchPh:"Search a place (e.g. Talkha)", clickHint:"Or click the map to pick a point.", analyze:"Analyze site",
    kComp:"Competitors", kNear:"Closest competitor (m)", kTransit:"Transit stops", kAttr:"Attractors", kDemand:"Demand score", kCompIdx:"Competition index",
    footer:"Map data © OpenStreetMap contributors · University project",
    pick:"Pick a point on the map first", loading:"Collecting map data... can take up to a minute",
    busy:"The map server is busy, try again shortly", fail:"Something went wrong, try again", none:"No results",
    ok:"✔ Reviewer confirmed every number in the report matches the data", bad:"⚠ Reviewer found numbers that do not match: ",
    cache:" (cached data)", other:"Attractors", comp:"Competitor" }
};
const LABEL = { RECOMMENDED:{ar:"موصى به",en:"Recommended"}, CONDITIONAL:{ar:"موصى به بشروط",en:"Conditional"}, NOT_RECOMMENDED:{ar:"غير موصى به",en:"Not recommended"} };
const COLOR = { RECOMMENDED:"#16a34a", CONDITIONAL:"#d97706", NOT_RECOMMENDED:"#dc2626" };

let lang = "ar", point = null, last = null, marker = null, circle = null, layer = null;
const $ = id => document.getElementById(id);

const map = L.map("map").setView([31.0522, 31.3731], 14);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(map);
layer = L.layerGroup().addTo(map);

function setPoint(lat, lon) {
  point = { lat, lon };
  if (marker) marker.setLatLng([lat, lon]); else marker = L.marker([lat, lon]).addTo(map);
  drawCircle();
  $("analyze").disabled = false;
  $("status").textContent = "";
}
function drawCircle() {
  if (!point) return;
  if (circle) map.removeLayer(circle);
  circle = L.circle([point.lat, point.lon], { radius: +$("radius").value, color: "#14b8a6", weight: 2, fillOpacity: .08 }).addTo(map);
}
map.on("click", e => setPoint(e.latlng.lat, e.latlng.lng));
$("radius").oninput = () => { $("radiusVal").textContent = $("radius").value; drawCircle(); };

async function doSearch() {
  const q = $("search").value.trim();
  if (!q) return;
  const ul = $("results"); ul.innerHTML = "";
  try {
    const res = await fetch("/api/geocode?q=" + encodeURIComponent(q));
    const items = await res.json();
    if (!Array.isArray(items) || !items.length) { ul.innerHTML = `<li>${T[lang].none}</li>`; return; }
    items.forEach(it => {
      const li = document.createElement("li");
      li.textContent = it.name;
      li.onclick = () => { map.setView([it.lat, it.lon], 15); setPoint(it.lat, it.lon); ul.innerHTML = ""; };
      ul.appendChild(li);
    });
  } catch { ul.innerHTML = `<li>${T[lang].fail}</li>`; }
}
$("searchBtn").onclick = doSearch;
$("search").onkeydown = e => { if (e.key === "Enter") doSearch(); };

function md(text) {  // ماركداون بسيط: عناوين ## وقوايم -
  let html = "", inList = false;
  for (const line of text.split("\n")) {
    if (line.startsWith("## ")) { if (inList) { html += "</ul>"; inList = false; } html += `<h2>${line.slice(3)}</h2>`; }
    else if (line.startsWith("- ")) { if (!inList) { html += "<ul>"; inList = true; } html += `<li>${line.slice(2)}</li>`; }
    else if (line.trim()) { if (inList) { html += "</ul>"; inList = false; } html += `<p>${line}</p>`; }
  }
  return html + (inList ? "</ul>" : "");
}

function render() {
  if (!last) return;
  const d = last, s = d.stats, sc = d.scores, rep = d.reports[lang], rv = d.reviews[lang];
  $("out").classList.remove("hidden");
  $("scoreNum").textContent = sc.final_weighted_score;
  $("gauge").style.setProperty("--p", sc.final_weighted_score);
  $("gauge").style.setProperty("--c", COLOR[d.status]);
  $("badge").textContent = LABEL[d.status][lang];
  $("badge").className = "badge " + d.status;
  $("takeaways").innerHTML = rep.key_takeaways.map(t => `<li>${t}</li>`).join("");
  $("reviewNote").textContent = (rv.ok ? T[lang].ok : T[lang].bad + rv.unknown_numbers.join(", ")) +
    (d.data_source === "cache" ? T[lang].cache : "");
  $("kComp").textContent = s.competitors_count;
  $("kNear").textContent = s.closest_competitor_dist_m ?? "-";
  $("kTransit").textContent = s.transit_stations_count;
  $("kAttr").textContent = s.footfall_attractors_count;
  $("kDemand").textContent = sc.demand_score;
  $("kCompIdx").textContent = sc.competition_index;
  $("report").innerHTML = md(rep.summary_text);
}

function drawPlaces(places) {
  layer.clearLayers();
  places.forEach(p => {
    const c = p.kind === "competitor" ? "#ef4444" : p.kind === "transit" ? "#3b82f6" : "#f59e0b";
    L.circleMarker([p.lat, p.lon], { radius: 6, color: "#fff", weight: 1, fillColor: c, fillOpacity: .95 })
      .bindPopup(`${p.name || "-"}<br>${p.distance_m} m`).addTo(layer);
  });
}

$("analyze").onclick = async () => {
  if (!point) { $("status").textContent = T[lang].pick; return; }
  $("analyze").disabled = true;
  $("status").textContent = T[lang].loading;
  try {
    const res = await fetch("/api/analyze", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...point, radius: +$("radius").value, business: $("business").value }) });
    if (res.status === 503) { $("status").textContent = T[lang].busy; return; }
    if (!res.ok) { $("status").textContent = T[lang].fail; return; }
    last = await res.json();
    $("status").textContent = "";
    drawPlaces(last.places);
    render();
    $("out").scrollIntoView({ behavior: "smooth" });
  } catch { $("status").textContent = T[lang].fail; }
  finally { $("analyze").disabled = false; }
};

function setLang(l) {
  lang = l;
  document.documentElement.lang = l;
  document.documentElement.dir = l === "ar" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach(el => el.textContent = T[l][el.dataset.i18n]);
  document.querySelectorAll("[data-i18n-ph]").forEach(el => el.placeholder = T[l][el.dataset.i18nPh]);
  document.querySelectorAll("#business option").forEach(o => o.textContent = o.dataset[l]);
  $("langBtn").textContent = l === "ar" ? "English" : "العربية";
  render();
}
$("langBtn").onclick = () => setLang(lang === "ar" ? "en" : "ar");

// رابط مشاركة: /?lat=..&lon=..&business=cafe&radius=500&run=1
(function fromUrl() {
  const q = new URLSearchParams(location.search);
  if (!q.get("lat") || !q.get("lon")) return;
  map.setView([+q.get("lat"), +q.get("lon")], 15);
  setPoint(+q.get("lat"), +q.get("lon"));
  if (q.get("business")) $("business").value = q.get("business");
  if (q.get("radius")) { $("radius").value = q.get("radius"); $("radiusVal").textContent = q.get("radius"); drawCircle(); }
  if (q.get("run")) $("analyze").click();
})();
