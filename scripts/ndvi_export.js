// Script for rebuilding annual Sentinel-2 NDVI composites, 2022-2025, in the Google Earth Engine code editor.
// Its result was not compared pixel by pixel with the archived images in data/raw/sentinel2, from which the study starts.
// Median of all images of a year with less than 20 % cloud, keeping the scene classes vegetation (4),
// bare soil (5) and water (6). Exported at 100 m in UTM 32N to Google Drive.
var box = ee.Geometry.Rectangle([8.45, 45.0, 9.55, 45.65]);

[2022, 2023, 2024, 2025].forEach(function (year) {
  var ndvi = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
    .filterBounds(box)
    .filterDate(ee.Date.fromYMD(year, 1, 1), ee.Date.fromYMD(year + 1, 1, 1))
    .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))
    .map(function (image) {
      var scl = image.select('SCL');
      return image.normalizedDifference(['B8', 'B4'])
        .updateMask(scl.eq(4).or(scl.eq(5)).or(scl.eq(6)));
    })
    .median().clip(box).rename('ndvi').toFloat();

  Export.image.toDrive({
    image: ndvi, description: 'ndvi_annual_' + year, region: box,
    scale: 100, crs: 'EPSG:32632', maxPixels: 1e10
  });
});
