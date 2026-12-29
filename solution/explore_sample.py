import geopandas as gpd

important = gpd.read_file(
    "tutorials/sample_data/toy_important_areas.geojson"
)

protected = gpd.read_file(
    "tutorials/sample_data/toy_protected_areas.geojson"
)

joined = gpd.sjoin(
    important,
    protected[["site_id", "geometry"]],
    how="left",
    predicate="intersects",
)

print("\nIMPORTANT AREAS")
print(important.columns)

print("\nPROTECTED AREAS")
print(protected.columns)

print(joined)

protected_ids = set(
    joined.loc[
        joined["site_id"].notna(),
        "region_id"
    ]
)

print("\nPROTECTED REGION IDS")
print(protected_ids)

important["is_gap"] = ~important["region_id"].isin(protected_ids)

print(
    important[
        ["region_id", "name", "is_gap"]
    ]
)