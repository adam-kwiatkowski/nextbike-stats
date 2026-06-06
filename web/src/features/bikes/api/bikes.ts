import { queryOptions, useQuery } from "@tanstack/react-query"

import { api } from "@/lib/api-client"
import type { QueryConfig } from "@/lib/react-query"
import type {
  Bike,
  BikeWithState,
  BikeListResponse,
  BikeWithHistory,
  BikeHistoryGeoJsonResponse,
  BikeListGeoJsonResponse,
  BikeListParams,
  HistoryParams,
} from "@/types/api"

// ---------------------------------------------------------------------------
//  GET /bikes/
// ---------------------------------------------------------------------------
function getBikes(
  params: BikeListParams & { output?: never }
): Promise<BikeListResponse>
function getBikes(
  params: BikeListParams & { output: "geojson" }
): Promise<BikeListGeoJsonResponse>
function getBikes(
  params: BikeListParams = {}
): Promise<BikeListResponse | BikeListGeoJsonResponse> {
  return api.get("/bikes", { params })
}

export { getBikes }

export const getBikesQueryOptions = (params: BikeListParams = {}) => {
  return queryOptions({
    queryKey: ["bikes", params],
    queryFn: () => getBikes(params as BikeListParams & { output?: never }),
  })
}

type UseBikesOptions = {
  params?: BikeListParams
  queryConfig?: QueryConfig<typeof getBikesQueryOptions>
}

export const useBikes = ({ params, queryConfig }: UseBikesOptions = {}) => {
  return useQuery({
    ...getBikesQueryOptions(params),
    ...queryConfig,
  })
}

// ---------------------------------------------------------------------------
//  GET /bikes/:number/
// ---------------------------------------------------------------------------

export const getBike = (number: string): Promise<Bike> => {
  return api.get(`/bikes/${number}`)
}

export const getBikeQueryOptions = (number: string) => {
  return queryOptions({
    queryKey: ["bikes", number],
    queryFn: () => getBike(number),
  })
}

type UseBikeOptions = {
  number: string
  queryConfig?: QueryConfig<typeof getBikeQueryOptions>
}

export const useBike = ({ number, queryConfig }: UseBikeOptions) => {
  return useQuery({
    ...getBikeQueryOptions(number),
    ...queryConfig,
  })
}

// ---------------------------------------------------------------------------
//  GET /bikes/:number/details/
// ---------------------------------------------------------------------------

export const getBikeDetails = (number: string): Promise<BikeWithState> => {
  return api.get(`/bikes/${number}/details`)
}

export const getBikeDetailsQueryOptions = (number: string) => {
  return queryOptions({
    queryKey: ["bikes", number, "details"],
    queryFn: () => getBikeDetails(number),
  })
}

type UseBikeDetailsOptions = {
  number: string
  queryConfig?: QueryConfig<typeof getBikeDetailsQueryOptions>
}

export const useBikeDetails = ({
  number,
  queryConfig,
}: UseBikeDetailsOptions) => {
  return useQuery({
    ...getBikeDetailsQueryOptions(number),
    ...queryConfig,
  })
}

// ---------------------------------------------------------------------------
//  GET /bikes/:number/history/
// ---------------------------------------------------------------------------

function getBikeHistory(
  number: string,
  params: HistoryParams & { output?: never }
): Promise<BikeWithHistory>
function getBikeHistory(
  number: string,
  params: HistoryParams & { output: "geojson" }
): Promise<BikeHistoryGeoJsonResponse>
function getBikeHistory(
  number: string,
  params: HistoryParams & { output?: "geojson" } = {}
): Promise<BikeWithHistory | BikeHistoryGeoJsonResponse> {
  return api.get(`/bikes/${number}/history`, { params })
}

export { getBikeHistory }

export const getBikeHistoryQueryOptions = (
  number: string,
  params: HistoryParams = {}
) => {
  return queryOptions({
    queryKey: ["bikes", number, "history", params],
    queryFn: () =>
      getBikeHistory(number, params as HistoryParams & { output?: never }),
  })
}

type UseBikeHistoryOptions = {
  number: string
  params?: HistoryParams
  queryConfig?: QueryConfig<typeof getBikeHistoryQueryOptions>
}

export const useBikeHistory = ({
  number,
  params,
  queryConfig,
}: UseBikeHistoryOptions) => {
  return useQuery({
    ...getBikeHistoryQueryOptions(number, params),
    ...queryConfig,
  })
}
