"use client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { acknowledgeAnomaly, listAnomalies } from "@/lib/api";

export function useAnomalies(params?: { vin?: string; severity?: string }) {
  return useQuery({
    queryKey: ["anomalies", params],
    queryFn:  () => listAnomalies(params),
    refetchInterval: 30_000,
  });
}

export function useAcknowledgeAnomaly() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, by }: { id: string; by: string }) => acknowledgeAnomaly(id, by),
    onSuccess:  () => qc.invalidateQueries({ queryKey: ["anomalies"] }),
  });
}
