// DermaSense AI — All-India Place Search, Exact Click-to-Pin GPS, Embedded Google Maps & Nearby Hospitals

const CITY_COORDINATES_FALLBACK = {
  hyderabad: [17.385044, 78.486671],
  vijayawada: [16.506174, 80.648015],
  guntur: [16.306652, 80.43654],
  chirala: [15.8238, 80.3522],
  bapatla: [15.9044, 80.4675],
  ongole: [15.5057, 80.0499],
  tenali: [16.2428, 80.64],
  nellore: [14.4426, 79.9865],
  visakhapatnam: [17.686815, 83.218482],
  vizag: [17.686815, 83.218482],
  rajahmundry: [17.0005, 81.804],
  kakinada: [16.9891, 82.2475],
  tirupati: [13.628756, 79.419179],
  kurnool: [15.8281, 78.0373],
  anantapur: [14.6819, 77.6006],
  kadapa: [14.4673, 78.8242],
  eluru: [16.7107, 81.0952],
  warangal: [17.968901, 79.594054],
  khammam: [17.2473, 80.1514],
  karimnagar: [18.4386, 79.1288],
  nizamabad: [18.6725, 78.0941],
  bengaluru: [12.971599, 77.594566],
  bangalore: [12.971599, 77.594566],
  chennai: [13.08268, 80.270718],
  coimbatore: [11.0168, 76.9558],
  madurai: [9.9252, 78.1198],
  kochi: [9.9312, 76.2673],
  mumbai: [19.075984, 72.877656],
  pune: [18.52043, 73.856744],
  nagpur: [21.1458, 79.0882],
  delhi: [28.613939, 77.209021],
  kolkata: [22.5726, 88.3639],
  ahmedabad: [23.0225, 72.5714],
  jaipur: [26.9124, 75.7873],
  lucknow: [26.8467, 80.9462],
  bhopal: [23.2599, 77.4126],
  indore: [22.7196, 75.8577],
  patna: [25.5941, 85.1376],
  bhubaneswar: [20.2961, 85.8245],
};

function haversineKm(lat1, lon1, lat2, lon2) {
  const toRad = (deg) => (deg * Math.PI) / 180;
  const R = 6371;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

async function resolvePlaceCoordinates(query) {
  const clean = (query || "").trim();
  if (!clean) return null;

  try {
    const resp = await fetch(
      `https://nominatim.openstreetmap.org/search?format=json&limit=1&countrycodes=in&q=${encodeURIComponent(clean)}`
    );
    if (resp.ok) {
      const items = await resp.json();
      if (Array.isArray(items) && items.length > 0) {
        return [parseFloat(items[0].lat), parseFloat(items[0].lon), items[0].display_name || clean];
      }
    }
  } catch (e) {}

  const lower = clean.toLowerCase();
  for (const [cityKey, coords] of Object.entries(CITY_COORDINATES_FALLBACK)) {
    if (lower.includes(cityKey)) {
      return [coords[0], coords[1], clean];
    }
  }
  return null;
}

function requestBrowserGps(onSuccess, onError) {
  if (!navigator.geolocation) {
    onError({ code: 0, message: "Geolocation is not supported by this browser." });
    return;
  }
  navigator.geolocation.getCurrentPosition(
    onSuccess,
    () => {
      navigator.geolocation.getCurrentPosition(onSuccess, onError, {
        enableHighAccuracy: false,
        timeout: 12000,
        maximumAge: 120000,
      });
    },
    { enableHighAccuracy: true, timeout: 6000, maximumAge: 0 }
  );
}

document.addEventListener("DOMContentLoaded", async () => {
  const gpsBtn = document.getElementById("detectGpsBtn");
  const gpsRadar = document.getElementById("gpsRadarIndicator");
  const gpsStatus = document.getElementById("gpsStatusText");
  const latInput = document.getElementById("gpsLatInput");
  const lngInput = document.getElementById("gpsLngInput");
  const searchForm = document.getElementById("doctorSearchForm");
  const citySearchInput = searchForm ? searchForm.querySelector('input[name="city"]') : null;
  const mapEl = document.getElementById("nearbyDoctorsMap");
  const addrInput = document.getElementById("gpsAddressInput");
  const pinAddrBtn = document.getElementById("pinAddressGpsBtn");

  let map = null;
  let userMarker = null;
  let userCircle = null;
  let liveWatchId = null;
  let latestCoords = null;
  let publicLayerGroup = null;
  let routeLayer = null;
  let isResolvingFormSubmit = false;

  let liveBar = null;
  let shareBtn = null;
  let stopBtn = null;
  if (gpsStatus && gpsStatus.parentElement) {
    liveBar = document.createElement("div");
    liveBar.style.cssText = "display:none;gap:8px;margin-top:8px;flex-wrap:wrap;align-items:center;";
    liveBar.innerHTML = `
      <span style="font-size:12px;font-weight:600;color:#0f766e;">● Live Location Active (Tip: Click anywhere on the map to adjust your exact spot)</span>
      <button type="button" id="shareLiveLocationBtn" style="padding:4px 10px;font-size:12px;border-radius:6px;border:1px solid #0f766e;background:#fff;color:#0f766e;cursor:pointer;">Share Live Location</button>
      <button type="button" id="stopLiveLocationBtn" style="padding:4px 10px;font-size:12px;border-radius:6px;border:1px solid #dc2626;background:#fff;color:#dc2626;cursor:pointer;">Stop Live</button>
    `;
    gpsStatus.parentElement.appendChild(liveBar);
    shareBtn = document.getElementById("shareLiveLocationBtn");
    stopBtn = document.getElementById("stopLiveLocationBtn");
  }

  if (mapEl && mapEl.closest(".card")) {
    const mapCard = mapEl.closest(".card");
    const publicPanel = document.createElement("section");
    publicPanel.className = "card";
    publicPanel.style.marginTop = "1.25rem";
    publicPanel.id = "publicNearbyClinicsCard";
    publicPanel.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.75rem;margin-bottom:0.75rem;">
        <div>
          <h3 class="card-title" style="margin:0;">Nearby Hospitals, Clinics &amp; Dermatologists (In-Page Directory)</h3>
          <p class="muted" style="margin:0.2rem 0 0;font-size:0.86rem;">
            Search any place in India or use GPS to see nearby hospitals &amp; skin clinics right inside this page. <em>External directory — not verified on DermaSense AI.</em>
          </p>
        </div>
        <button type="button" id="toggleEmbeddedGmapsBtn" class="btn btn-sm btn-outline">
          Hide Google Maps View
        </button>
      </div>
      <div id="routeInfoBanner" style="display:none;padding:0.6rem 0.9rem;border-radius:8px;background:#eff6ff;border:1px solid #bfdbfe;color:#1e40af;font-size:0.88rem;margin-bottom:0.85rem;"></div>
      <div id="embeddedGmapsWrap" style="display:block;margin-bottom:1rem;">
        <iframe
          id="embeddedGmapsFrame"
          title="Nearby Dermatologists Google Map"
          style="width:100%;height:400px;border:1px solid #cbd5e1;border-radius:12px;"
          loading="lazy"
          referrerpolicy="no-referrer-when-downgrade">
        </iframe>
      </div>
      <div id="publicClinicsList" class="muted" style="font-size:0.9rem;">
        Enter any city/town in India or click <strong>Use My Live GPS</strong> to list nearby hospitals &amp; clinics.
      </div>
    `;
    mapCard.insertAdjacentElement("afterend", publicPanel);
  }

  const toggleGmapsBtn = document.getElementById("toggleEmbeddedGmapsBtn");
  const gmapsWrap = document.getElementById("embeddedGmapsWrap");
  const gmapsFrame = document.getElementById("embeddedGmapsFrame");

  function syncEmbeddedGoogleMap(lat, lng, placeLabel) {
    if (!gmapsFrame) return;
    const q = placeLabel ? `hospital+dermatologist+in+${encodeURIComponent(placeLabel)}` : "dermatologist+hospital";
    gmapsFrame.src = `https://maps.google.com/maps?q=${q}&ll=${lat.toFixed(6)},${lng.toFixed(6)}&z=12&output=embed`;
  }

  if (toggleGmapsBtn && gmapsWrap) {
    toggleGmapsBtn.addEventListener("click", () => {
      const isHidden = gmapsWrap.style.display === "none";
      if (isHidden) {
        const c = latestCoords || { lat: 15.8238, lng: 80.3522 };
        syncEmbeddedGoogleMap(c.lat, c.lng, citySearchInput?.value?.trim());
        gmapsWrap.style.display = "block";
        toggleGmapsBtn.textContent = "Hide Google Maps View";
      } else {
        gmapsWrap.style.display = "none";
        toggleGmapsBtn.textContent = "Show Google Maps View";
      }
    });
  }

  async function drawInPageRoute(fromLat, fromLng, toLat, toLng, placeName) {
    const banner = document.getElementById("routeInfoBanner");
    const gmapsDirUrl = `https://www.google.com/maps/dir/?api=1&origin=${fromLat},${fromLng}&destination=${toLat},${toLng}`;

    // 1. Update Embedded Google Maps Frame & scroll to it immediately
    if (gmapsWrap) gmapsWrap.style.display = "block";
    if (toggleGmapsBtn) toggleGmapsBtn.textContent = "Hide Google Maps View";
    if (gmapsFrame) {
      gmapsFrame.src = `https://maps.google.com/maps?saddr=${fromLat},${fromLng}&daddr=${toLat},${toLng}&output=embed`;
      gmapsFrame.scrollIntoView({ behavior: "smooth", block: "center" });
    } else if (mapEl) {
      mapEl.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    if (banner) {
      banner.style.display = "block";
      banner.innerHTML = `<strong>Route to ${placeName}:</strong> Loading distance... <a href="${gmapsDirUrl}" target="_blank" rel="noopener" style="margin-left:8px;font-weight:700;text-decoration:underline;">Open in Google Maps</a>`;
    }

    if (!map || typeof L === "undefined") return;

    if (routeLayer) {
      map.removeLayer(routeLayer);
      routeLayer = null;
    }

    try {
      const osrmUrl = `https://router.project-osrm.org/route/v1/driving/${fromLng},${fromLat};${toLng},${toLat}?overview=full&geometries=geojson`;
      const resp = await fetch(osrmUrl);
      if (!resp.ok) throw new Error("Route unavailable");
      const data = await resp.json();
      const route = data.routes && data.routes[0];
      if (!route || !route.geometry) throw new Error("No route");

      const latLngs = route.geometry.coordinates.map(([lng, lat]) => [lat, lng]);
      routeLayer = L.polyline(latLngs, {
        color: "#0284c7",
        weight: 4.5,
        opacity: 0.9,
      }).addTo(map);
      map.fitBounds(routeLayer.getBounds(), { padding: [35, 35] });

      const km = (route.distance / 1000).toFixed(1);
      const mins = Math.max(1, Math.round(route.duration / 60));
      if (banner) {
        banner.style.display = "block";
        banner.innerHTML = `<strong>Route to ${placeName}:</strong> ${km} km &middot; ~${mins} min drive <a href="${gmapsDirUrl}" target="_blank" rel="noopener" style="margin-left:8px;font-weight:700;text-decoration:underline;">Open in Google Maps</a>`;
      }
    } catch (e) {
      routeLayer = L.polyline(
        [
          [fromLat, fromLng],
          [toLat, toLng],
        ],
        { color: "#0284c7", weight: 3, dashArray: "6 6" }
      ).addTo(map);
      map.fitBounds(routeLayer.getBounds(), { padding: [35, 35] });
      const km = haversineKm(fromLat, fromLng, toLat, toLng).toFixed(1);
      if (banner) {
        banner.style.display = "block";
        banner.innerHTML = `<strong>Direct Distance to ${placeName}:</strong> ~${km} km <a href="${gmapsDirUrl}" target="_blank" rel="noopener" style="margin-left:8px;font-weight:700;text-decoration:underline;">Open in Google Maps</a>`;
      }
    }
  }

  async function fetchNominatimNearbyFallback(lat, lng, placeLabel) {
    const delta = 0.25;
    const left = (lng - delta).toFixed(4);
    const right = (lng + delta).toFixed(4);
    const top = (lat + delta).toFixed(4);
    const bottom = (lat - delta).toFixed(4);

    const terms = placeLabel
      ? [`hospital ${placeLabel}`, `clinic ${placeLabel}`, "hospital", "clinic"]
      : ["hospital", "clinic"];
    const collected = [];
    const seen = new Set();

    for (const term of terms) {
      try {
        const url = `https://nominatim.openstreetmap.org/search?format=json&limit=10&countrycodes=in&bounded=1&viewbox=${left},${top},${right},${bottom}&q=${encodeURIComponent(term)}`;
        const resp = await fetch(url);
        if (!resp.ok) continue;
        const items = await resp.json();
        for (const item of items) {
          const pLat = parseFloat(item.lat);
          const pLng = parseFloat(item.lon);
          const rawName = (item.display_name || "").split(",")[0].trim();
          if (!rawName || !Number.isFinite(pLat) || !Number.isFinite(pLng)) continue;
          const key = rawName.toLowerCase();
          if (seen.has(key)) continue;
          seen.add(key);
          collected.push({
            name: rawName,
            kind: item.type || "hospital",
            address: (item.display_name || "").split(",").slice(1, 4).join(",").trim(),
            phone: "",
            lat: pLat,
            lng: pLng,
            distKm: haversineKm(lat, lng, pLat, pLng),
          });
        }
      } catch (e) {}
      if (collected.length >= 10) break;
    }
    return collected.sort((a, b) => a.distKm - b.distKm).slice(0, 10);
  }

  async function loadPublicNearbyClinics(lat, lng, placeLabel) {
    const listEl = document.getElementById("publicClinicsList");
    syncEmbeddedGoogleMap(lat, lng, placeLabel);
    if (!listEl) return;

    listEl.innerHTML = `Searching nearby hospitals &amp; clinics${placeLabel ? " near " + placeLabel : ""}...`;

    let places = [];
    const query = `
      [out:json][timeout:10];
      (
        node["amenity"~"clinic|doctors|hospital"](around:25000,${lat},${lng});
        node["healthcare"~"doctor|clinic|centre"](around:25000,${lat},${lng});
        way["amenity"~"clinic|doctors|hospital"](around:25000,${lat},${lng});
      );
      out center 25;
    `;

    try {
      const resp = await fetch("https://overpass-api.de/api/interpreter", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: "data=" + encodeURIComponent(query),
      });
      if (resp.ok) {
        const data = await resp.json();
        const elements = Array.isArray(data.elements) ? data.elements : [];
        places = elements
          .map((item) => {
            const tags = item.tags || {};
            const pLat = item.lat ?? item.center?.lat;
            const pLng = item.lon ?? item.center?.lon;
            if (!Number.isFinite(pLat) || !Number.isFinite(pLng) || !tags.name) return null;
            return {
              name: tags.name,
              kind: tags.healthcare || tags.amenity || "clinic",
              address: [tags["addr:full"], tags["addr:street"], tags["addr:city"]].filter(Boolean).join(", "),
              phone: tags.phone || tags["contact:phone"] || "",
              lat: pLat,
              lng: pLng,
              distKm: haversineKm(lat, lng, pLat, pLng),
            };
          })
          .filter(Boolean)
          .sort((a, b) => a.distKm - b.distKm)
          .slice(0, 10);
      }
    } catch (e) {}

    if (places.length === 0) {
      places = await fetchNominatimNearbyFallback(lat, lng, placeLabel);
    }

    if (map && typeof L !== "undefined") {
      if (!publicLayerGroup) {
        publicLayerGroup = L.layerGroup().addTo(map);
      } else {
        publicLayerGroup.clearLayers();
      }
      places.forEach((p, idx) => {
        const marker = L.circleMarker([p.lat, p.lng], {
          radius: 7,
          color: "#1d4ed8",
          fillColor: "#3b82f6",
          fillOpacity: 0.9,
          weight: 2,
        }).addTo(publicLayerGroup);

        marker.bindPopup(
          `<strong>${p.name}</strong><br/>${p.distKm.toFixed(1)} km away<br/>` +
            `<button type="button" class="btn btn-sm popup-route-btn" data-idx="${idx}" style="margin-top:4px;">Show Route on Map</button>`
        );
      });
    }

    if (places.length === 0) {
      listEl.innerHTML =
        "Use the embedded Google Maps above to click any nearby clinic pin for its address and phone number.";
      return;
    }

    listEl.innerHTML = `
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:0.75rem;">
        ${places
          .map(
            (p, idx) => `
            <div style="padding:0.85rem;border:1px solid #e2e8f0;border-radius:10px;background:#f8fafc;">
              <div style="font-weight:700;color:#0f172a;">${p.name}</div>
              <div style="font-size:0.82rem;color:#0369a1;margin:0.2rem 0;">
                ${p.distKm.toFixed(1)} km away &middot; ${p.kind}
              </div>
              ${p.address ? `<div style="font-size:0.82rem;color:#475569;">${p.address}</div>` : ""}
              <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:0.55rem;">
                <button type="button" class="btn btn-sm btn-outline inpage-route-btn" data-idx="${idx}">Show Route on Map</button>
                ${p.phone ? `<a href="tel:${p.phone}" class="btn btn-sm">Call ${p.phone}</a>` : ""}
              </div>
            </div>
          `
          )
          .join("")}
      </div>
    `;

    document.querySelectorAll(".inpage-route-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const place = places[Number(btn.dataset.idx)];
        if (place) {
          drawInPageRoute(lat, lng, place.lat, place.lng, place.name);
        }
      });
    });

    map?.on("popupopen", () => {
      document.querySelectorAll(".popup-route-btn").forEach((btn) => {
        btn.onclick = () => {
          const place = places[Number(btn.dataset.idx)];
          if (place) {
            drawInPageRoute(lat, lng, place.lat, place.lng, place.name);
          }
        };
      });
    });
  }

  function updateUserPinOnMap(lat, lng, accuracyMeters) {
    latestCoords = { lat, lng };
    if (latInput) latInput.value = Number(lat).toFixed(6);
    if (lngInput) lngInput.value = Number(lng).toFixed(6);

    if (!map || typeof L === "undefined") return;

    if (!userCircle) {
      userCircle = L.circle([lat, lng], {
        radius: accuracyMeters && accuracyMeters > 100 ? Math.min(accuracyMeters, 2500) : 2500,
        color: "#0f766e",
        fillColor: "#14b8a6",
        fillOpacity: 0.12,
        weight: 1.5,
      }).addTo(map);
    } else {
      userCircle.setLatLng([lat, lng]);
    }

    if (!userMarker) {
      userMarker = L.circleMarker([lat, lng], {
        radius: 9,
        color: "#0f766e",
        fillColor: "#14b8a6",
        fillOpacity: 0.95,
        weight: 3,
      })
        .addTo(map)
        .bindPopup("<strong>Reference Location</strong>")
        .openPopup();
    } else {
      userMarker.setLatLng([lat, lng]);
    }
  }

  let initialLat = mapEl ? parseFloat(mapEl.getAttribute("data-user-lat")) : NaN;
  let initialLng = mapEl ? parseFloat(mapEl.getAttribute("data-user-lng")) : NaN;
  const typedCityOnLoad = citySearchInput ? citySearchInput.value.trim() : "";

  if ((!Number.isFinite(initialLat) || !Number.isFinite(initialLng)) && typedCityOnLoad) {
    const foundCity = await resolvePlaceCoordinates(typedCityOnLoad);
    if (foundCity) {
      initialLat = foundCity[0];
      initialLng = foundCity[1];
    }
  }

  if (mapEl && typeof L !== "undefined") {
    const hasUserGps = Number.isFinite(initialLat) && Number.isFinite(initialLng);
    const center = hasUserGps ? [initialLat, initialLng] : [15.8238, 80.3522];
    map = L.map(mapEl).setView(center, hasUserGps ? 13 : 7);

    L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
      {
        attribution: "Tiles &copy; Esri",
        maxZoom: 19,
      }
    ).addTo(map);

    if (hasUserGps) {
      updateUserPinOnMap(initialLat, initialLng, 500);
      if (liveBar) liveBar.style.display = "flex";
      loadPublicNearbyClinics(initialLat, initialLng, typedCityOnLoad);
    } else {
      syncEmbeddedGoogleMap(center[0], center[1], "");
    }

    map.on("click", (e) => {
      if (liveWatchId !== null) {
        navigator.geolocation.clearWatch(liveWatchId);
        liveWatchId = null;
      }
      sessionStorage.removeItem("dermasense_live_gps");
      const { lat, lng } = e.latlng;
      updateUserPinOnMap(lat, lng, 250);
      if (liveBar) liveBar.style.display = "flex";
      if (gpsStatus) {
        gpsStatus.textContent = `Exact map pin set (${lat.toFixed(5)}, ${lng.toFixed(5)}). Updating nearby clinics...`;
      }
      loadPublicNearbyClinics(lat, lng, "");
    });

    const bounds = [];
    if (hasUserGps) bounds.push([initialLat, initialLng]);
    let nearestClinicCoords = null;

    document.querySelectorAll(".doctor-geo-item").forEach((el) => {
      const dLat = parseFloat(el.getAttribute("data-lat"));
      const dLng = parseFloat(el.getAttribute("data-lng"));
      if (!Number.isFinite(dLat) || !Number.isFinite(dLng)) return;

      if (!nearestClinicCoords) nearestClinicCoords = [dLat, dLng];

      const name = el.getAttribute("data-name");
      const clinic = el.getAttribute("data-clinic");
      const city = el.getAttribute("data-city");
      const dist = el.getAttribute("data-distance");
      const url = el.getAttribute("data-url");

      const distLabel = dist ? `<br/><em>${dist} km away</em>` : "";
      const marker = L.marker([dLat, dLng]).addTo(map);
      marker.bindPopup(
        `<strong>${name}</strong><br/>${clinic}, ${city}${distLabel}<br/><a href="${url}">View Profile &amp; Slots</a>`
      );
      bounds.push([dLat, dLng]);
    });

    if (hasUserGps && nearestClinicCoords) {
      L.polyline([[initialLat, initialLng], nearestClinicCoords], {
        color: "#0369a1",
        weight: 2.5,
        dashArray: "6 6",
        opacity: 0.85,
      }).addTo(map);
    }

    if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [35, 35], maxZoom: 13 });
    }
  } else if (mapEl) {
    mapEl.innerHTML =
      '<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#475569;padding:1rem;text-align:center;">Map tiles unavailable offline — GPS coordinates and distance sorting still work normally.</div>';
  }

  function submitCoordinates(lat, lng, label) {
    if (latInput) latInput.value = Number(lat).toFixed(6);
    if (lngInput) lngInput.value = Number(lng).toFixed(6);
    if (gpsRadar) gpsRadar.classList.add("scanning");
    if (gpsStatus) {
      gpsStatus.textContent = `GPS pinned (${Number(lat).toFixed(4)}, ${Number(lng).toFixed(4)})${label ? " — " + label : ""}. Sorting nearest clinics...`;
    }
    if (searchForm) {
      isResolvingFormSubmit = true;
      searchForm.submit();
    }
  }

  if (searchForm && citySearchInput) {
    searchForm.addEventListener("submit", async (e) => {
      if (isResolvingFormSubmit) return;
      const cityText = citySearchInput.value.trim();
      if (!cityText) return;

      e.preventDefault();
      sessionStorage.removeItem("dermasense_live_gps");
      const found = await resolvePlaceCoordinates(cityText);
      if (found) {
        if (latInput) latInput.value = Number(found[0]).toFixed(6);
        if (lngInput) lngInput.value = Number(found[1]).toFixed(6);
      }
      isResolvingFormSubmit = true;
      searchForm.submit();
    });
  }

  function startLiveWatch(shouldSubmitFirst) {
    if (!navigator.geolocation) {
      if (gpsStatus) gpsStatus.textContent = "GPS geolocation is not supported here. Click on the map or enter your area below.";
      return;
    }

    if (gpsRadar) gpsRadar.classList.add("scanning");
    if (gpsStatus) gpsStatus.textContent = "Acquiring most accurate location...";
    if (gpsBtn) gpsBtn.disabled = true;

    let submitted = !shouldSubmitFirst;

    const onPos = (pos) => {
      const { latitude, longitude, accuracy } = pos.coords;
      sessionStorage.setItem("dermasense_live_gps", "1");

      if (!submitted) {
        submitted = true;
        submitCoordinates(latitude, longitude, "Live Location Sharing");
        return;
      }

      updateUserPinOnMap(latitude, longitude, accuracy);
      if (map && !map._userZoomed) {
        map.panTo([latitude, longitude]);
      }
      if (liveBar) liveBar.style.display = "flex";
      if (gpsBtn) {
        gpsBtn.disabled = false;
        gpsBtn.textContent = "Live GPS Active";
      }
      if (gpsStatus) {
        gpsStatus.textContent = `Live location (${latitude.toFixed(5)}, ${longitude.toFixed(5)}) · Accuracy ~${Math.round(accuracy || 0)}m (Click map to fine-tune)`;
      }
    };

    const onErr = (err) => {
      sessionStorage.removeItem("dermasense_live_gps");
      if (gpsRadar) gpsRadar.classList.remove("scanning");
      if (gpsBtn) gpsBtn.disabled = false;
      if (gpsStatus) {
        const hint =
          err.code === 1
            ? "Location permission denied. Allow Location in your browser & Windows Settings, or click on the map."
            : `Live GPS unavailable (${err.message}). Click on the map or enter your area below.`;
        gpsStatus.textContent = hint;
      }
    };

    if (shouldSubmitFirst) {
      requestBrowserGps(onPos, onErr);
      return;
    }

    liveWatchId = navigator.geolocation.watchPosition(onPos, onErr, {
      enableHighAccuracy: true,
      timeout: 12000,
      maximumAge: 10000,
    });
  }

  if (sessionStorage.getItem("dermasense_live_gps") === "1" && navigator.geolocation) {
    startLiveWatch(false);
  }

  if (gpsBtn && searchForm) {
    gpsBtn.addEventListener("click", () => {
      if (liveWatchId !== null) {
        navigator.geolocation.clearWatch(liveWatchId);
        liveWatchId = null;
      }
      startLiveWatch(true);
    });
  }

  if (shareBtn) {
    shareBtn.addEventListener("click", async () => {
      if (!latestCoords) return;
      const mapsUrl = `https://www.google.com/maps?q=${latestCoords.lat.toFixed(6)},${latestCoords.lng.toFixed(6)}`;
      if (navigator.share) {
        try {
          await navigator.share({
            title: "My Live Location — DermaSense AI",
            text: "Here is my current location for dermatology clinic directions:",
            url: mapsUrl,
          });
          return;
        } catch (e) {}
      }
      try {
        await navigator.clipboard.writeText(mapsUrl);
        shareBtn.textContent = "Copied Map Link!";
        setTimeout(() => {
          shareBtn.textContent = "Share Live Location";
        }, 2500);
      } catch (e) {
        window.prompt("Copy your live location link:", mapsUrl);
      }
    });
  }

  if (stopBtn) {
    stopBtn.addEventListener("click", () => {
      if (liveWatchId !== null) {
        navigator.geolocation.clearWatch(liveWatchId);
        liveWatchId = null;
      }
      sessionStorage.removeItem("dermasense_live_gps");
      if (gpsRadar) gpsRadar.classList.remove("scanning");
      if (liveBar) liveBar.style.display = "none";
      if (gpsBtn) {
        gpsBtn.disabled = false;
        gpsBtn.textContent = "Use My Live GPS";
      }
      if (gpsStatus) gpsStatus.textContent = "Live location sharing stopped.";
    });
  }

  if (pinAddrBtn && addrInput && searchForm) {
    const handleCityPin = async () => {
      const q = addrInput.value.trim();
      if (!q) return;
      sessionStorage.removeItem("dermasense_live_gps");
      pinAddrBtn.disabled = true;
      pinAddrBtn.textContent = "Locating...";
      const found = await resolvePlaceCoordinates(q);
      if (found) {
        if (citySearchInput) citySearchInput.value = q;
        submitCoordinates(found[0], found[1], q);
      } else {
        pinAddrBtn.disabled = false;
        pinAddrBtn.textContent = "Pin Location on GPS Map";
        if (gpsStatus) gpsStatus.textContent = `Could not resolve "${q}". Try a larger nearby city or click directly on the map.`;
      }
    };

    pinAddrBtn.addEventListener("click", handleCityPin);
    addrInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        handleCityPin();
      }
    });
  }

  document.querySelectorAll(".gps-city-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      sessionStorage.removeItem("dermasense_live_gps");
      if (citySearchInput) citySearchInput.value = chip.dataset.city || "";
      submitCoordinates(chip.dataset.lat, chip.dataset.lng, chip.dataset.city);
    });
  });

  const clinicGpsBtn = document.getElementById("fillClinicGpsBtn");
  if (clinicGpsBtn) {
    clinicGpsBtn.addEventListener("click", () => {
      if (!navigator.geolocation) return;
      clinicGpsBtn.disabled = true;
      clinicGpsBtn.textContent = "Locating...";
      requestBrowserGps(
        (pos) => {
          const latField = document.getElementById("id_latitude");
          const lngField = document.getElementById("id_longitude");
          if (latField) latField.value = pos.coords.latitude.toFixed(6);
          if (lngField) lngField.value = pos.coords.longitude.toFixed(6);
          clinicGpsBtn.disabled = false;
          clinicGpsBtn.textContent = "GPS Coordinates Filled";
        },
        () => {
          clinicGpsBtn.disabled = false;
          clinicGpsBtn.textContent = "Use Current Clinic GPS (Blocked — Try City Lookup)";
        }
      );
    });
  }

  const lookupClinicBtn = document.getElementById("lookupClinicGpsBtn");
  if (lookupClinicBtn) {
    lookupClinicBtn.addEventListener("click", async () => {
      const cityEl = document.getElementById("id_city");
      const addrEl = document.getElementById("id_clinic_address");
      const query = [addrEl ? addrEl.value : "", cityEl ? cityEl.value : ""].filter(Boolean).join(", ");
      if (!query) return;
      lookupClinicBtn.disabled = true;
      lookupClinicBtn.textContent = "Looking up...";
      const found = (await resolvePlaceCoordinates(query)) || (await resolvePlaceCoordinates(cityEl ? cityEl.value : ""));
      if (found) {
        const latField = document.getElementById("id_latitude");
        const lngField = document.getElementById("id_longitude");
        if (latField) latField.value = Number(found[0]).toFixed(6);
        if (lngField) lngField.value = Number(found[1]).toFixed(6);
        lookupClinicBtn.textContent = "Clinic GPS Found";
      } else {
        lookupClinicBtn.textContent = "Find GPS from Clinic City";
      }
      lookupClinicBtn.disabled = false;
    });
  }
});