import { useState } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Navigation, MapPin, AlertCircle, Sparkles } from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { evacuation, family, ai } from "@/lib/api";
import { useToast } from "@/components/ui/use-toast";

export default function EvacuationPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [showCreatePlan, setShowCreatePlan] = useState(false);
  const [planName, setPlanName] = useState("");
  const [originAddress, setOriginAddress] = useState("");
  const [destAddress, setDestAddress] = useState("");
  const [selectedGroupId, setSelectedGroupId] = useState<number | null>(null);

  // Fetch family groups
  const { data: groups } = useQuery({
    queryKey: ["family-groups"],
    queryFn: family.getGroups,
  });

  // Fetch evacuation plans
  const { data: plans } = useQuery({
    queryKey: ["evacuation-plans", selectedGroupId],
    queryFn: () => evacuation.getPlans(selectedGroupId!),
    enabled: !!selectedGroupId,
  });

  // Create plan mutation
  const createPlanMutation = useMutation({
    mutationFn: async (data: any) => {
      // In a real app, we'd geocode the addresses
      // For now, use placeholder coordinates
      return evacuation.createPlan({
        ...data,
        origin: { lat: 40.7128, lng: -74.0060, address: originAddress },
        destination: { lat: 40.7580, lng: -73.9855, address: destAddress },
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evacuation-plans"] });
      setShowCreatePlan(false);
      resetForm();
      toast({
        title: "Plan created",
        description: "Your evacuation plan has been created successfully.",
      });
    },
    onError: (error: any) => {
      toast({
        title: "Error",
        description: error.message || "Could not create plan",
        variant: "destructive",
      });
    },
  });

  function resetForm() {
    setPlanName("");
    setOriginAddress("");
    setDestAddress("");
  }

  function handleCreatePlan(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedGroupId) {
      toast({
        title: "No group selected",
        description: "Please select a family group first.",
        variant: "destructive",
      });
      return;
    }

    createPlanMutation.mutate({
      groupId: selectedGroupId,
      name: planName,
    });
  }

  return (
    <Layout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Evacuation Planning</h1>
            <p className="text-gray-600 mt-1">
              Plan and manage evacuation routes for your family
            </p>
          </div>
          <Button
            onClick={() => setShowCreatePlan(!showCreatePlan)}
            className="gap-2"
            disabled={!selectedGroupId}
          >
            <Navigation className="h-4 w-4" />
            Create Plan
          </Button>
        </div>

        {/* Group Selection */}
        <Card>
          <CardHeader>
            <CardTitle>Select Family Group</CardTitle>
            <CardDescription>
              Choose which group to create evacuation plans for
            </CardDescription>
          </CardHeader>
          <CardContent>
            {groups && groups.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {groups.map((group: any) => (
                  <Button
                    key={group.id}
                    variant={selectedGroupId === group.id ? "default" : "outline"}
                    onClick={() => setSelectedGroupId(group.id)}
                  >
                    {group.name}
                  </Button>
                ))}
              </div>
            ) : (
              <p className="text-gray-600">
                No family groups found. Create a group in the Family Groups page first.
              </p>
            )}
          </CardContent>
        </Card>

        {/* Create Plan Form */}
        {showCreatePlan && (
          <Card>
            <CardHeader>
              <CardTitle>Create Evacuation Plan</CardTitle>
              <CardDescription>
                Plan a safe evacuation route for your family
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreatePlan} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="planName">Plan Name</Label>
                  <Input
                    id="planName"
                    placeholder="e.g., Hurricane Route to Shelter"
                    value={planName}
                    onChange={(e) => setPlanName(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="origin">Starting Location</Label>
                  <Input
                    id="origin"
                    placeholder="e.g., 123 Main St, City, State"
                    value={originAddress}
                    onChange={(e) => setOriginAddress(e.target.value)}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="destination">Destination</Label>
                  <Input
                    id="destination"
                    placeholder="e.g., Safe Haven Shelter, City, State"
                    value={destAddress}
                    onChange={(e) => setDestAddress(e.target.value)}
                    required
                  />
                </div>
                <div className="flex gap-2">
                  <Button type="submit" disabled={createPlanMutation.isPending}>
                    {createPlanMutation.isPending ? "Creating..." : "Create Plan"}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setShowCreatePlan(false)}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        {/* Plans List */}
        <div className="space-y-4">
          <h2 className="text-xl font-semibold">
            {selectedGroupId ? "Evacuation Plans" : "Select a group to view plans"}
          </h2>

          {selectedGroupId && plans ? (
            plans.length > 0 ? (
              <div className="grid gap-4">
                {plans.map((plan: any) => (
                  <Card key={plan.id}>
                    <CardHeader>
                      <div className="flex items-start justify-between">
                        <div>
                          <CardTitle className="flex items-center gap-2">
                            <Navigation className="h-5 w-5" />
                            {plan.name}
                          </CardTitle>
                          <CardDescription className="mt-2">
                            {plan.origin?.address} → {plan.destination?.address}
                          </CardDescription>
                        </div>
                        {plan.isActive && (
                          <span className="px-3 py-1 bg-green-100 text-green-700 text-sm font-medium rounded-full">
                            Active
                          </span>
                        )}
                      </div>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      {plan.estimatedDuration && (
                        <div className="flex items-center gap-4 text-sm">
                          <div className="flex items-center gap-2">
                            <AlertCircle className="h-4 w-4 text-gray-500" />
                            <span>Duration: {plan.estimatedDuration} min</span>
                          </div>
                          {plan.estimatedDistance && (
                            <div className="flex items-center gap-2">
                              <MapPin className="h-4 w-4 text-gray-500" />
                              <span>Distance: {plan.estimatedDistance.toFixed(1)} km</span>
                            </div>
                          )}
                        </div>
                      )}

                      {plan.aiRecommendations && (
                        <div className="bg-blue-50 p-4 rounded-lg">
                          <div className="flex items-start gap-2">
                            <Sparkles className="h-5 w-5 text-blue-600 mt-0.5" />
                            <div>
                              <div className="font-medium text-blue-900 mb-1">
                                AI Recommendations
                              </div>
                              <p className="text-sm text-blue-800">
                                {plan.aiRecommendations}
                              </p>
                            </div>
                          </div>
                        </div>
                      )}

                      <div className="flex gap-2">
                        <Button variant="outline" size="sm">
                          View on Map
                        </Button>
                        <Button variant="outline" size="sm">
                          {plan.isActive ? "Deactivate" : "Activate"}
                        </Button>
                        <Button variant="outline" size="sm" className="gap-1">
                          <Sparkles className="h-3 w-3" />
                          Get AI Analysis
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="py-8 text-center text-gray-600">
                  No evacuation plans yet. Create your first plan to get started.
                </CardContent>
              </Card>
            )
          ) : (
            <Card>
              <CardContent className="py-8 text-center text-gray-600">
                Select a family group to view evacuation plans.
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </Layout>
  );
}
