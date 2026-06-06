import type { Feature, FeatureCollection, Point, LineString } from "geojson"

// =============================================================================
//  Primitives
// =============================================================================

/** ISO 8601 datetime string, e.g. "2024-06-05T14:30:00Z" */
type ISODatetime = string

// =============================================================================
//  Core domain types
// =============================================================================

export interface BikeType {
  uid: number
  name: string
  group_id: number
  form_factor_code: string
  parent_type_uid: number | null
  description: string
  info: string
  warning: string
}

export interface BikeTypeCount {
  bike_type_uid: number
  total: number
  bike_type: BikeType
}

export interface StationMinimal {
  uid: number
  name: string
  number: number
}

interface BikeNested {
  number: string
  bike_type: BikeType
}

export interface BikeState {
  timestamp: ISODatetime
  battery_percentage: number | null
  battery_estimated_range_km: number | null
  location: Point
  bike: BikeNested
}

export interface BikeStateWithStation {
  timestamp: ISODatetime
  battery_percentage: number | null
  battery_estimated_range_km: number | null
  location: Point
  station: StationMinimal | null
}

export interface StationState {
  timestamp: ISODatetime
  bike_count: number
  free_racks: number
  bike_numbers: string[]
  bikes: BikeState[]
  bike_types: BikeTypeCount[]
}

// =============================================================================
//  Station responses
// =============================================================================

export interface StationProperties {
  uid: number
  number: number
  name: string
  bike_racks: number
  freestanding: boolean
}

export interface StationWithStateProperties extends StationProperties {
  latest_state: StationState | null
}

export interface StationWithHistoryProperties extends StationProperties {
  history: StationState[]
}

/** GET /stations/<uid>/ */
export type StationFeature = Feature<Point, StationProperties>

/** GET /stations/<uid>/details/ and GET /stations/ items */
export type StationWithStateFeature = Feature<Point, StationWithStateProperties>

/** GET /stations/ */
export type StationListResponse = FeatureCollection<
  Point,
  StationWithStateProperties
>

/** GET /stations/<uid>/history/ */
export type StationWithHistoryFeature = Feature<
  Point,
  StationWithHistoryProperties
>

// =============================================================================
//  Station statistics
// =============================================================================

export type StatisticsBucket = "1h" | "6h" | "1d"

export interface BikeTypeAvg {
  bike_type_uid: number
  avg_total: number
}

export interface StatisticsDataPoint {
  timestamp: ISODatetime
  bike_count: number
  free_racks: number
  by_type: BikeTypeAvg[]
}

/** GET /stations/<uid>/statistics/ */
export interface StationStatisticsResponse {
  station_uid: number
  bucket: StatisticsBucket
  series: StatisticsDataPoint[]
}

// =============================================================================
//  Bike responses
// =============================================================================

export interface Bike {
  number: string
  created_at: ISODatetime
  updated_at: ISODatetime
  bike_type: BikeType | null
}

/** GET /bikes/<number>/details/ */
export interface BikeWithState extends Bike {
  latest_state: BikeStateWithStation | null
}

/** GET /bikes/ (default JSON) */
export interface BikeListResponse {
  count: number
  next: string | null
  previous: string | null
  results: BikeWithState[]
}

/** GET /bikes/<number>/history/ */
export interface BikeWithHistory extends Bike {
  history: BikeStateWithStation[]
}

// =============================================================================
//  GeoJSON output variants
// =============================================================================

export interface BikePointProperties {
  type: "state"
  timestamp: ISODatetime
  battery_percentage: number | null
  battery_estimated_range_km: number | null
  station?: StationMinimal
}

export interface BikeTrackProperties {
  type: "track"
  bike_number: string
}

export type BikeStateFeature = Feature<Point, BikePointProperties>
export type BikeTrackFeature = Feature<LineString, BikeTrackProperties>

/**
 * GET /bikes/<number>/history/?output=geojson
 *
 * Non-standard: carries top-level `properties` alongside `features`.
 * The `FeatureCollection` type from geojson doesn't accommodate this, so we
 * extend it manually.
 */
export interface BikeHistoryGeoJsonResponse extends FeatureCollection<
  Point | LineString,
  BikePointProperties | BikeTrackProperties
> {
  properties: {
    bike_number: string
    bike_type: BikeType | null
  }
  features: (BikeStateFeature | BikeTrackFeature)[]
}

export interface BikeListPointProperties {
  number: string
  bike_type: BikeType | null
  timestamp: ISODatetime
  battery_percentage: number | null
  battery_estimated_range_km: number | null
  station?: StationMinimal
}

/** GET /bikes/?output=geojson */
export type BikeListGeoJsonResponse = FeatureCollection<
  Point,
  BikeListPointProperties
>

// =============================================================================
//  Search
// =============================================================================

/** GET /search/?q=<query> */
export interface SearchResponse {
  stations: StationMinimal[]
  bikes: Bike[]
}

// =============================================================================
//  Query param shapes
// =============================================================================

export interface StationListParams {
  bikes?: boolean
  q?: string
}

export interface HistoryParams {
  from?: ISODatetime
  to?: ISODatetime
}

export interface BikeListParams {
  types?: string
  q?: string
  output?: "geojson"
}

export interface StatisticsParams extends HistoryParams {
  bucket?: StatisticsBucket
}
