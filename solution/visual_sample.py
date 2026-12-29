import geopandas as gpd
import matplotlib.pyplot as plt

important = gpd.read_file(
    "tutorials/sample_data/toy_important_areas.geojson"
)

protected = gpd.read_file(
    "tutorials/sample_data/toy_protected_areas.geojson"
)

ax = important.plot(
    color="lightblue",
    edgecolor="black"
)

protected.plot(
    ax=ax,
    color="red",
    alpha=0.5
)

plt.show()