"use client";
import { useQuery } from "@tanstack/react-query";
import { getFleet } from "@/lib/api";

export function useFleet() {
  return useQuery({
    queryKey: ["fleet"],
    queryFn:  getFleet,
    refetchInterval: 60_000,
  });
}
