// Region details panel, shared by the regions layer and the upload layer.
// Built with textContent, never innerHTML: names come from the datasets and
// from user uploads, so they must be shown as text, not parsed as HTML.
export function showRegionDetails(props) {
  const panel = document.getElementById("selected-region");
  const heading = document.createElement("h3");
  heading.textContent = props.name ?? "(unnamed region)";

  const list = document.createElement("dl");
  const rows = [
    ["Dataset", props.dataset ?? "-"],
    ["Category", props.region_type ?? "-"],
    ["ISO3", props.iso3 ?? "-"],
    ["Area (km2)", props.area_km2 ? Number(props.area_km2).toLocaleString() : "-"],
  ];
  for (const [label, value] of rows) {
    const term = document.createElement("dt");
    term.textContent = label;
    const detail = document.createElement("dd");
    detail.textContent = String(value);
    list.append(term, detail);
  }
  panel.replaceChildren(heading, list);
}

// Gap details (same panel). textContent only, like showRegionDetails.
export function showGapDetails(props) {
  const panel = document.getElementById("selected-region");
  const heading = document.createElement("h3");
  heading.textContent = props.name ?? "(unnamed area)";

  const number = (value, digits) =>
    value === null || value === undefined || value === "" || Number.isNaN(Number(value))
      ? "-"
      : Number(value).toLocaleString(undefined, { maximumFractionDigits: digits });
  const pct = Number(props.pct_unprotected);
  const rows = [
    ["Dataset", props.dataset ?? "-"],
    ["ISO3", props.iso3 ?? "-"],
    ["Area (km2)", number(props.area_km2, 0)],
    ["Gap (km2)", number(props.gap_km2, 0)],
    ["Unprotected", props.pct_unprotected == null || Number.isNaN(pct) ? "-" : `${pct.toFixed(1)}%`],
  ];
  const list = document.createElement("dl");
  for (const [label, value] of rows) {
    const term = document.createElement("dt");
    term.textContent = label;
    const detail = document.createElement("dd");
    detail.textContent = String(value);
    list.append(term, detail);
  }
  panel.replaceChildren(heading, list);
}
