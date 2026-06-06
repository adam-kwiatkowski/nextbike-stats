import { queryOptions, useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api-client";
import type { QueryConfig } from "@/lib/react-query";
import type {
  StationFeature,
  StationListResponse,
  StationWithStateFeature,
  StationWithHistoryFeature,
  StationStatisticsResponse,
  StationListParams,
  HistoryParams,
  StatisticsParams,
} from "@/types/api";

// ---------------------------------------------------------------------------
//  GET /stations/
// ---------------------------------------------------------------------------

export const getStations = (
  params: StationListParams = {},
): Promise<StationListResponse> => {
  return api.get("/stations", { params });
};

export const getStationsQueryOptions = (params: StationListParams = {}) => {
  return queryOptions({
    queryKey: ["stations", params],
    queryFn: () => getStations(params),
  });
};

type UseStationsOptions = {
  params?: StationListParams;
  queryConfig?: QueryConfig<typeof getStationsQueryOptions>;
};

export const useStations = ({ params, queryConfig }: UseStationsOptions = {}) => {
  return useQuery({
    ...getStationsQueryOptions(params),
    ...queryConfig,
  });
};

// ---------------------------------------------------------------------------
//  GET /stations/:uid/
// ---------------------------------------------------------------------------

export const getStation = (uid: number): Promise<StationFeature> => {
  return api.get(`/stations/${uid}`);
};

export const getStationQueryOptions = (uid: number) => {
  return queryOptions({
    queryKey: ["stations", uid],
    queryFn: () => getStation(uid),
  });
};

type UseStationOptions = {
  uid: number;
  queryConfig?: QueryConfig<typeof getStationQueryOptions>;
};

export const useStation = ({ uid, queryConfig }: UseStationOptions) => {
  return useQuery({
    ...getStationQueryOptions(uid),
    ...queryConfig,
  });
};

// ---------------------------------------------------------------------------
//  GET /stations/:uid/details/
// ---------------------------------------------------------------------------

export const getStationDetails = (uid: number): Promise<StationWithStateFeature> => {
  return api.get(`/stations/${uid}/details`);
};

export const getStationDetailsQueryOptions = (uid: number) => {
  return queryOptions({
    queryKey: ["stations", uid, "details"],
    queryFn: () => getStationDetails(uid),
  });
};

type UseStationDetailsOptions = {
  uid: number;
  queryConfig?: QueryConfig<typeof getStationDetailsQueryOptions>;
};

export const useStationDetails = ({ uid, queryConfig }: UseStationDetailsOptions) => {
  return useQuery({
    ...getStationDetailsQueryOptions(uid),
    ...queryConfig,
  });
};

// ---------------------------------------------------------------------------
//  GET /stations/:uid/history/
// ---------------------------------------------------------------------------

export const getStationHistory = (
  uid: number,
  params: HistoryParams = {},
): Promise<StationWithHistoryFeature> => {
  return api.get(`/stations/${uid}/history`, { params });
};

export const getStationHistoryQueryOptions = (
  uid: number,
  params: HistoryParams = {},
) => {
  return queryOptions({
    queryKey: ["stations", uid, "history", params],
    queryFn: () => getStationHistory(uid, params),
  });
};

type UseStationHistoryOptions = {
  uid: number;
  params?: HistoryParams;
  queryConfig?: QueryConfig<typeof getStationHistoryQueryOptions>;
};

export const useStationHistory = ({ uid, params, queryConfig }: UseStationHistoryOptions) => {
  return useQuery({
    ...getStationHistoryQueryOptions(uid, params),
    ...queryConfig,
  });
};

// ---------------------------------------------------------------------------
//  GET /stations/:uid/statistics/
// ---------------------------------------------------------------------------

export const getStationStatistics = (
  uid: number,
  params: StatisticsParams = {},
): Promise<StationStatisticsResponse> => {
  return api.get(`/stations/${uid}/statistics`, { params });
};

export const getStationStatisticsQueryOptions = (
  uid: number,
  params: StatisticsParams = {},
) => {
  return queryOptions({
    queryKey: ["stations", uid, "statistics", params],
    queryFn: () => getStationStatistics(uid, params),
  });
};

type UseStationStatisticsOptions = {
  uid: number;
  params?: StatisticsParams;
  queryConfig?: QueryConfig<typeof getStationStatisticsQueryOptions>;
};

export const useStationStatistics = ({
  uid,
  params,
  queryConfig,
}: UseStationStatisticsOptions) => {
  return useQuery({
    ...getStationStatisticsQueryOptions(uid, params),
    ...queryConfig,
  });
};