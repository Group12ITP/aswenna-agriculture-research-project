# Find My Field Size

Standalone frontend workspace: ?tab=field-size. The sidebar entry does not update journey or calculator acreage.

## Use

1. Choose a district, navigate the map, enter coordinates, or explicitly request the current location.
2. Tap field corners in boundary order; include bends for irregular outlines.
3. Finish the boundary. Drag numbered corners or edit their latitude/longitude. Undo and redo include clears, moves, removals and imports.
4. Read acres, square metres, hectares, perches, perimeter and side lengths. North-south/east-west spans describe the coordinate-aligned bounding extent, not rectangular dimensions used to calculate area.
5. Download the finished boundary as GeoJSON for later import. Coordinates are not saved automatically. Navigating away discards the in-memory outline unless downloaded.

## Maps and location

Leaflet 1.9.4 displays Esri's public World Imagery raster service by default and an OpenStreetMap street-map alternative. Visible attribution is retained. Internet access is needed for tiles. No Google Maps API key is used. Imagery age, clarity, service availability and provider terms apply. Map sources are isolated in FieldMap.jsx so a deployment can select a licensed provider. Review the provider's current terms for production deployment. No bulk downloading or offline tile cache is implemented.

References:
- https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer
- https://www.arcgis.com/home/item.html?id=10df2279f9684e4a9f6a7f08febac2a9
- https://operations.osmfoundation.org/policies/tiles/

Current-location access happens only on a user click. Phone geolocation needs HTTPS and permission. Desktop localhost is suitable for development; ordinary HTTP LAN addresses on phones do not provide the same secure context. The accuracy circle shows positional uncertainty, not an area confidence interval. A single location pin does not define a field.

GPS denial does not disable coordinate entry or map navigation. Tile errors are reported and users can switch layers. Corner entry and calculations work independently of tile loading.

## Measurement rules

Turf 7.2.0 computes spherical geodesic polygon area in square metres. Side lengths use haversine distances on the same mean-Earth radius. One acre is 4046.8564224 m², one hectare is 10000 m² and one acre is 160 perches.

Results are estimated horizontal/map area, not terrain-surface area or a cadastral survey. The first version supports one simple polygon. Holes, multiple polygons, date-line-crossing outlines, self-crossing/touching boundaries, duplicate corners and zero-area outlines are rejected. Maximum 300 corners; maximum import size 250 KB. GeoJSON is longitude/latitude with a closed ring; editor coordinates are latitude/longitude without repeating the starting corner.

Downloads include precise coordinates. Nothing is uploaded to the prediction backend. The selected map provider receives tile requests for the viewed area.

## Verification

fieldGeometry.test.jsx covers one-acre rectangles in Sri Lanka, reverse order, concave outlines, units, perimeter, validation, history and GeoJSON round trips. FieldSizePage.test.jsx runs the actual Leaflet component in jsdom to exercise corner editing, layer switching, finish/clear/undo, invalid boundaries and simulated GPS success, denial and secure-context errors. These tests do not establish real-device GPS accuracy or imagery alignment.

### Locations copied from a phone
Open “Use a location from your phone” and paste decimal latitude, longitude, a geo URI, or a Google/Apple Maps URL containing coordinates. The map centres on a purple marker without adding corners or claiming device accuracy. Short map links are not fetched or expanded; open them yourself and copy the full URL or coordinates. Parsing happens in the browser. Existing outlines are preserved.
