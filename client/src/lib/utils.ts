import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDistance(meters: number): string {
  const km = meters / 1000;
  if (km < 1) {
    return `${Math.round(meters)}m`;
  }
  return `${km.toFixed(1)}km`;
}

export function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);

  if (hours > 0) {
    return `${hours}h ${minutes}m`;
  }
  return `${minutes}m`;
}

export function getSeverityColor(severity: string): string {
  switch (severity.toLowerCase()) {
    case "critical":
    case "extreme":
      return "text-red-600";
    case "high":
    case "severe":
      return "text-orange-600";
    case "medium":
    case "moderate":
      return "text-yellow-600";
    default:
      return "text-blue-600";
  }
}

export function getStatusColor(status: string): string {
  switch (status.toLowerCase()) {
    case "safe":
      return "bg-green-500";
    case "danger":
      return "bg-red-500";
    case "evacuating":
      return "bg-yellow-500";
    default:
      return "bg-gray-500";
  }
}
