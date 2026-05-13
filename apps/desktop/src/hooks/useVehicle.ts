"use client";
import { useQuery } from "@tanstack/react-query";
import { getVehicle, getSignalHistory } from "@/lib/api";
import type { SignalRange } from "@/types";

export function useVehicle(vin: string) {
  return useQuery({
    queryKey: ["vehicle", vin],
    queryFn:  () => getVehicle(vin),
    enabled:  !!vin,
  });
}

export function useSignalHistory(vin: string, path: string, range: SignalRange = "24h") {
  return useQuery({
    queryKey: ["signals", vin, path, range],
    queryFn:  () => getSignalHistory(vin, path, range),
    enabled:  !!vin && !!path,
    refetchInterval: 30_000,
  });
}
