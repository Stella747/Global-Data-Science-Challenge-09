// Shared Leaflet map (whole-world initial view) and OpenStreetMap base tiles.
// Other modules import `map` and add their layers to it.
export const map = L.map("map").setView([20, 0], 2);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  attribution: "&copy; OpenStreetMap contributors",
  maxZoom: 18,
}).addTo(map);