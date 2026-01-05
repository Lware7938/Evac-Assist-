import { useEffect, useState } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { AlertTriangle, Users, Navigation, Cloud, MapPin } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { weather, family } from "@/lib/api";
import { useWebSocket } from "@/contexts/WebSocketContext";
import { useToast } from "@/components/ui/use-toast";

export default function DashboardPage() {
  const { toast } = useToast();
  const { lastMessage, isConnected } = useWebSocket();
  const [location, setLocation] = useState<{ lat: number; lon: number } | null>(null);

  // Get user location
  useEffect(() => {
    if ("geolocation" in navigator) {
      navigator.geolocation.getCurrentPosition(
        (position) => {
          setLocation({
            lat: position.coords.latitude,
            lon: position.coords.longitude,
          });
        },
        (error) => {
          console.error("Geolocation error:", error);
        }
      );
    }
  }, []);

  // Fetch weather data
  const { data: currentWeather } = useQuery({
    queryKey: ["weather", location?.lat, location?.lon],
    queryFn: () => weather.getCurrent(location!.lat, location!.lon),
    enabled: !!location,
  });

  // Fetch family groups
  const { data: groups } = useQuery({
    queryKey: ["family-groups"],
    queryFn: family.getGroups,
  });

  // Handle WebSocket messages
  useEffect(() => {
    if (lastMessage) {
      if (lastMessage.type === "emergency_alert") {
        toast({
          title: "Emergency Alert!",
          description: lastMessage.message,
          variant: "destructive",
        });
      }
    }
  }, [lastMessage, toast]);

  return (
    <Layout>
      <div className="space-y-6">
        {/* Header */}
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="text-gray-600 mt-1">
            Monitor your family's safety and emergency alerts
          </p>
        </div>

        {/* Connection Status */}
        <div className="flex items-center gap-2">
          <div
            className={`h-2 w-2 rounded-full ${
              isConnected ? "bg-green-500" : "bg-red-500"
            }`}
          />
          <span className="text-sm text-gray-600">
            {isConnected ? "Connected" : "Disconnected"}
          </span>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                Family Groups
              </CardTitle>
              <Users className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{groups?.length || 0}</div>
              <p className="text-xs text-muted-foreground">
                Active groups
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                Weather Alerts
              </CardTitle>
              <AlertTriangle className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">0</div>
              <p className="text-xs text-muted-foreground">
                Active alerts
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                Current Temp
              </CardTitle>
              <Cloud className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {currentWeather?.main?.temp
                  ? `${Math.round(currentWeather.main.temp)}°C`
                  : "--"}
              </div>
              <p className="text-xs text-muted-foreground">
                {currentWeather?.weather?.[0]?.description || "No data"}
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">
                Location
              </CardTitle>
              <MapPin className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {location ? "Tracked" : "Unknown"}
              </div>
              <p className="text-xs text-muted-foreground">
                {location
                  ? `${location.lat.toFixed(2)}, ${location.lon.toFixed(2)}`
                  : "Enable location"}
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Current Weather */}
        {currentWeather && (
          <Card>
            <CardHeader>
              <CardTitle>Current Weather</CardTitle>
              <CardDescription>
                Real-time weather conditions in your area
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <div className="text-sm text-gray-600">Temperature</div>
                  <div className="text-lg font-semibold">
                    {Math.round(currentWeather.main.temp)}°C
                  </div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Feels Like</div>
                  <div className="text-lg font-semibold">
                    {Math.round(currentWeather.main.feels_like)}°C
                  </div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Humidity</div>
                  <div className="text-lg font-semibold">
                    {currentWeather.main.humidity}%
                  </div>
                </div>
                <div>
                  <div className="text-sm text-gray-600">Wind Speed</div>
                  <div className="text-lg font-semibold">
                    {currentWeather.wind.speed} m/s
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>
              Common emergency preparation tasks
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-3">
            <Button variant="outline" className="gap-2">
              <Navigation className="h-4 w-4" />
              Create Evacuation Plan
            </Button>
            <Button variant="outline" className="gap-2">
              <Users className="h-4 w-4" />
              Add Family Member
            </Button>
            <Button variant="outline" className="gap-2">
              <AlertTriangle className="h-4 w-4" />
              Send Emergency Alert
            </Button>
          </CardContent>
        </Card>
      </div>
    </Layout>
  );
}
