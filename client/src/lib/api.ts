// API client functions
const API_BASE = "/api";

export async function apiRequest<T>(
  endpoint: string,
  options?: RequestInit,
): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: "Request failed" }));
    throw new Error(error.error || "Request failed");
  }

  return response.json();
}

// Auth
export const auth = {
  register: (data: { username: string; password: string; email?: string; phoneNumber?: string }) =>
    apiRequest("/auth/register", { method: "POST", body: JSON.stringify(data) }),
  login: (data: { username: string; password: string }) =>
    apiRequest("/auth/login", { method: "POST", body: JSON.stringify(data) }),
  logout: () => apiRequest("/auth/logout", { method: "POST" }),
  me: () => apiRequest("/auth/me"),
};

// Family
export const family = {
  getGroups: () => apiRequest("/family/groups"),
  createGroup: (data: { name: string }) =>
    apiRequest("/family/groups", { method: "POST", body: JSON.stringify(data) }),
  getMembers: (groupId: number) => apiRequest(`/family/groups/${groupId}/members`),
  updateLocation: (memberId: number, data: { latitude: number; longitude: number; status: string }) =>
    apiRequest(`/family/members/${memberId}/location`, { method: "PATCH", body: JSON.stringify(data) }),
  joinGroup: (inviteCode: string) =>
    apiRequest("/family/groups/join", { method: "POST", body: JSON.stringify({ inviteCode }) }),
};

// Weather
export const weather = {
  getCurrent: (lat: number, lon: number) =>
    apiRequest(`/weather/current?lat=${lat}&lon=${lon}`),
  getForecast: (lat: number, lon: number) =>
    apiRequest(`/weather/forecast?lat=${lat}&lon=${lon}`),
  getAlerts: (lat: number, lon: number) =>
    apiRequest(`/weather/alerts?lat=${lat}&lon=${lon}`),
};

// Evacuation
export const evacuation = {
  getPlans: (groupId: number) => apiRequest(`/evacuation/plans?groupId=${groupId}`),
  createPlan: (data: any) =>
    apiRequest("/evacuation/plans", { method: "POST", body: JSON.stringify(data) }),
  getDirections: (origin: any, destination: any) =>
    apiRequest("/evacuation/directions", { method: "POST", body: JSON.stringify({ origin, destination }) }),
  activatePlan: (planId: number, isActive: boolean) =>
    apiRequest(`/evacuation/plans/${planId}/activate`, { method: "PATCH", body: JSON.stringify({ isActive }) }),
};

// AI
export const ai = {
  analyze: (data: any) =>
    apiRequest("/ai/analyze", { method: "POST", body: JSON.stringify(data) }),
  recommendRoute: (data: any) =>
    apiRequest("/ai/recommend-route", { method: "POST", body: JSON.stringify(data) }),
};

// Checklists
export const checklists = {
  get: (groupId?: number, category?: string) => {
    const params = new URLSearchParams();
    if (groupId) params.set("groupId", groupId.toString());
    if (category) params.set("category", category);
    return apiRequest(`/checklists?${params.toString()}`);
  },
  create: (data: any) =>
    apiRequest("/checklists", { method: "POST", body: JSON.stringify(data) }),
  getItems: (checklistId: number) => apiRequest(`/checklists/${checklistId}/items`),
  addItem: (checklistId: number, data: any) =>
    apiRequest(`/checklists/${checklistId}/items`, { method: "POST", body: JSON.stringify(data) }),
  updateItem: (itemId: number, data: { isCompleted: boolean }) =>
    apiRequest(`/checklists/items/${itemId}`, { method: "PATCH", body: JSON.stringify(data) }),
  createDefaultTemplates: () =>
    apiRequest("/checklists/templates/create-defaults", { method: "POST" }),
};

// Notifications
export const notifications = {
  sendEmergency: (data: { message: string; severity: string; location?: any }) =>
    apiRequest("/notifications/emergency", { method: "POST", body: JSON.stringify(data) }),
};
