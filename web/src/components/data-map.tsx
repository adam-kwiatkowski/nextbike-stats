import Map from "react-map-gl/maplibre"
import "maplibre-gl/dist/maplibre-gl.css"
import { useStations } from "@/features/stations/api/stations"

interface DataMapProps {}

function DataMap({}: DataMapProps) {
    const stationsQuery = useStations({
        page: 1
    })
  return (
    <Map
      style={{ width: "100%", height: "100%" }}
      mapStyle={"https://tiles.openfreemap.org/styles/positron"}
      attributionControl={false}
      initialViewState={{
        latitude: 52.23,
        longitude: 21.01,
        zoom: 12
      }}
    ></Map>
  )
}

export default DataMap
