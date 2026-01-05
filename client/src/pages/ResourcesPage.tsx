import { useState } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { CheckCircle2, Circle, AlertTriangle, Cloud, Flame, Droplets } from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { checklists } from "@/lib/api";
import { useToast } from "@/components/ui/use-toast";

export default function ResourcesPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [selectedCategory, setSelectedCategory] = useState<string>("all");

  // Fetch checklists
  const { data: allChecklists, isLoading } = useQuery({
    queryKey: ["checklists"],
    queryFn: () => checklists.get(),
  });

  // Toggle item completion
  const toggleItemMutation = useMutation({
    mutationFn: ({ itemId, isCompleted }: { itemId: number; isCompleted: boolean }) =>
      checklists.updateItem(itemId, { isCompleted }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["checklists"] });
    },
  });

  // Create default templates
  const createTemplatesMutation = useMutation({
    mutationFn: checklists.createDefaultTemplates,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["checklists"] });
      toast({
        title: "Templates created",
        description: "Default checklist templates have been created.",
      });
    },
  });

  function getCategoryIcon(category: string) {
    switch (category) {
      case "hurricane":
        return <Cloud className="h-5 w-5" />;
      case "wildfire":
        return <Flame className="h-5 w-5" />;
      case "flood":
        return <Droplets className="h-5 w-5" />;
      default:
        return <AlertTriangle className="h-5 w-5" />;
    }
  }

  function calculateProgress(checklist: any): number {
    if (!checklist.items || checklist.items.length === 0) return 0;
    const completed = checklist.items.filter((item: any) => item.isCompleted).length;
    return Math.round((completed / checklist.items.length) * 100);
  }

  const categories = ["all", "hurricane", "wildfire", "flood", "earthquake", "general"];

  return (
    <Layout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Emergency Resources</h1>
            <p className="text-gray-600 mt-1">
              Checklists and guides for emergency preparedness
            </p>
          </div>
          {allChecklists && allChecklists.length === 0 && (
            <Button
              onClick={() => createTemplatesMutation.mutate()}
              disabled={createTemplatesMutation.isPending}
            >
              {createTemplatesMutation.isPending
                ? "Loading templates..."
                : "Load Default Templates"}
            </Button>
          )}
        </div>

        {/* Category Tabs */}
        <Card>
          <CardHeader>
            <CardTitle>Emergency Categories</CardTitle>
            <CardDescription>
              Select a category to view relevant checklists
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Tabs value={selectedCategory} onValueChange={setSelectedCategory}>
              <TabsList className="grid grid-cols-3 md:grid-cols-6">
                {categories.map((cat) => (
                  <TabsTrigger key={cat} value={cat} className="capitalize">
                    {cat}
                  </TabsTrigger>
                ))}
              </TabsList>
            </Tabs>
          </CardContent>
        </Card>

        {/* Checklists */}
        {isLoading ? (
          <Card>
            <CardContent className="py-8 text-center text-gray-600">
              Loading checklists...
            </CardContent>
          </Card>
        ) : allChecklists && allChecklists.length > 0 ? (
          <div className="grid gap-6">
            {allChecklists
              .filter((list: any) =>
                selectedCategory === "all" ? true : list.category === selectedCategory
              )
              .map((checklist: any) => {
                const progress = calculateProgress(checklist);
                return (
                  <Card key={checklist.id}>
                    <CardHeader>
                      <div className="flex items-start justify-between">
                        <div className="flex items-start gap-3">
                          <div className="h-10 w-10 bg-blue-100 rounded-lg flex items-center justify-center text-blue-600">
                            {getCategoryIcon(checklist.category)}
                          </div>
                          <div>
                            <CardTitle>{checklist.title}</CardTitle>
                            <CardDescription className="mt-1">
                              {checklist.description}
                            </CardDescription>
                            <div className="flex items-center gap-2 mt-3">
                              <Progress value={progress} className="w-32" />
                              <span className="text-sm text-gray-600">{progress}%</span>
                            </div>
                          </div>
                        </div>
                        {checklist.isTemplate && (
                          <span className="px-2 py-1 bg-gray-100 text-gray-700 text-xs font-medium rounded">
                            Template
                          </span>
                        )}
                      </div>
                    </CardHeader>
                    <CardContent>
                      <div className="space-y-2">
                        {checklist.items && checklist.items.length > 0 ? (
                          checklist.items.map((item: any) => (
                            <div
                              key={item.id}
                              className="flex items-start gap-3 p-3 rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
                              onClick={() =>
                                toggleItemMutation.mutate({
                                  itemId: item.id,
                                  isCompleted: !item.isCompleted,
                                })
                              }
                            >
                              {item.isCompleted ? (
                                <CheckCircle2 className="h-5 w-5 text-green-600 mt-0.5 flex-shrink-0" />
                              ) : (
                                <Circle className="h-5 w-5 text-gray-400 mt-0.5 flex-shrink-0" />
                              )}
                              <div className="flex-1">
                                <div
                                  className={`font-medium ${
                                    item.isCompleted
                                      ? "line-through text-gray-500"
                                      : "text-gray-900"
                                  }`}
                                >
                                  {item.title}
                                </div>
                                {item.description && (
                                  <div className="text-sm text-gray-600 mt-1">
                                    {item.description}
                                  </div>
                                )}
                              </div>
                              {item.priority === "high" && !item.isCompleted && (
                                <span className="px-2 py-1 bg-red-100 text-red-700 text-xs font-medium rounded">
                                  High Priority
                                </span>
                              )}
                            </div>
                          ))
                        ) : (
                          <p className="text-gray-600 text-sm">No items in this checklist</p>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
          </div>
        ) : (
          <Card>
            <CardContent className="py-12 text-center">
              <AlertTriangle className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                No checklists available
              </h3>
              <p className="text-gray-600 mb-4">
                Load default templates to get started with emergency preparedness
              </p>
              <Button onClick={() => createTemplatesMutation.mutate()}>
                Load Default Templates
              </Button>
            </CardContent>
          </Card>
        )}

        {/* Emergency Tips */}
        <Card>
          <CardHeader>
            <CardTitle>Emergency Preparedness Tips</CardTitle>
            <CardDescription>
              Essential information for emergency situations
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div className="p-4 bg-blue-50 rounded-lg">
                <h4 className="font-medium text-blue-900 mb-2">Before an Emergency</h4>
                <ul className="text-sm text-blue-800 space-y-1">
                  <li>• Create an emergency communication plan</li>
                  <li>• Prepare an emergency supply kit</li>
                  <li>• Know your evacuation routes</li>
                  <li>• Keep important documents in a safe place</li>
                </ul>
              </div>
              <div className="p-4 bg-orange-50 rounded-lg">
                <h4 className="font-medium text-orange-900 mb-2">During an Emergency</h4>
                <ul className="text-sm text-orange-800 space-y-1">
                  <li>• Stay calm and follow your plan</li>
                  <li>• Monitor official emergency channels</li>
                  <li>• Keep your family informed</li>
                  <li>• Follow evacuation orders immediately</li>
                </ul>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </Layout>
  );
}
