import rasterio
from rasterio.windows import Window

input_tif = "dane/177_161950_M-33-48-D-d-4-3.tif"
output_tif = "dane/my_area_10cm.tif"

with rasterio.open(input_tif) as src:
    window = Window(col_off=2000, row_off=2000, width=8000, height=8000)
    transform = src.window_transform(window)
    data = src.read(window=window)

    profile = src.profile.copy()
    profile.update(
        width=8000,
        height=8000,
        transform=transform,
        crs="EPSG:2180",
        compress="jpeg",
        photometric="YCBCR"
    )

    with rasterio.open(output_tif, "w", **profile) as dst:
        dst.write(data)