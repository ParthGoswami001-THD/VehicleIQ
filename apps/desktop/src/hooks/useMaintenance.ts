"use client";
import { useQuery } from "@tanstack/react-query";
import { listMaintenance } from "@/lib/api";

export function useMaintenance(vin?: string) {
  return useQuery({
    queryKey: ["maintenance", vin],
    queryFn:  () => listMaintenance(vin),
    refetchInterval: 5 * 60_000, // 5 min
  });
}
