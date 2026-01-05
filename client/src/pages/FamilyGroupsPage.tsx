import { useState } from "react";
import Layout from "@/components/Layout";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Users, Plus, UserPlus, MapPin } from "lucide-react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { family } from "@/lib/api";
import { useToast } from "@/components/ui/use-toast";
import { getStatusColor } from "@/lib/utils";

export default function FamilyGroupsPage() {
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [showCreateGroup, setShowCreateGroup] = useState(false);
  const [showJoinGroup, setShowJoinGroup] = useState(false);
  const [groupName, setGroupName] = useState("");
  const [inviteCode, setInviteCode] = useState("");
  const [selectedGroup, setSelectedGroup] = useState<number | null>(null);

  // Fetch groups
  const { data: groups, isLoading } = useQuery({
    queryKey: ["family-groups"],
    queryFn: family.getGroups,
  });

  // Fetch members for selected group
  const { data: members } = useQuery({
    queryKey: ["group-members", selectedGroup],
    queryFn: () => family.getMembers(selectedGroup!),
    enabled: !!selectedGroup,
  });

  // Create group mutation
  const createGroupMutation = useMutation({
    mutationFn: (name: string) => family.createGroup({ name }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["family-groups"] });
      setShowCreateGroup(false);
      setGroupName("");
      toast({
        title: "Group created",
        description: "Your family group has been created successfully.",
      });
    },
    onError: (error: any) => {
      toast({
        title: "Error",
        description: error.message || "Could not create group",
        variant: "destructive",
      });
    },
  });

  // Join group mutation
  const joinGroupMutation = useMutation({
    mutationFn: (code: string) => family.joinGroup(code),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["family-groups"] });
      setShowJoinGroup(false);
      setInviteCode("");
      toast({
        title: "Joined group",
        description: "You have joined the family group successfully.",
      });
    },
    onError: (error: any) => {
      toast({
        title: "Error",
        description: error.message || "Could not join group",
        variant: "destructive",
      });
    },
  });

  function handleCreateGroup(e: React.FormEvent) {
    e.preventDefault();
    if (groupName.trim()) {
      createGroupMutation.mutate(groupName);
    }
  }

  function handleJoinGroup(e: React.FormEvent) {
    e.preventDefault();
    if (inviteCode.trim()) {
      joinGroupMutation.mutate(inviteCode);
    }
  }

  return (
    <Layout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Family Groups</h1>
            <p className="text-gray-600 mt-1">
              Coordinate with your family during emergencies
            </p>
          </div>
          <div className="flex gap-3">
            <Button onClick={() => setShowCreateGroup(!showCreateGroup)} className="gap-2">
              <Plus className="h-4 w-4" />
              Create Group
            </Button>
            <Button variant="outline" onClick={() => setShowJoinGroup(!showJoinGroup)} className="gap-2">
              <UserPlus className="h-4 w-4" />
              Join Group
            </Button>
          </div>
        </div>

        {/* Create Group Form */}
        {showCreateGroup && (
          <Card>
            <CardHeader>
              <CardTitle>Create New Group</CardTitle>
              <CardDescription>
                Start a new family group for emergency coordination
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCreateGroup} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="groupName">Group Name</Label>
                  <Input
                    id="groupName"
                    placeholder="e.g., Smith Family"
                    value={groupName}
                    onChange={(e) => setGroupName(e.target.value)}
                    required
                  />
                </div>
                <div className="flex gap-2">
                  <Button type="submit" disabled={createGroupMutation.isPending}>
                    {createGroupMutation.isPending ? "Creating..." : "Create Group"}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setShowCreateGroup(false)}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        {/* Join Group Form */}
        {showJoinGroup && (
          <Card>
            <CardHeader>
              <CardTitle>Join Existing Group</CardTitle>
              <CardDescription>
                Enter an invite code to join a family group
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleJoinGroup} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="inviteCode">Invite Code</Label>
                  <Input
                    id="inviteCode"
                    placeholder="Enter invite code"
                    value={inviteCode}
                    onChange={(e) => setInviteCode(e.target.value)}
                    required
                  />
                </div>
                <div className="flex gap-2">
                  <Button type="submit" disabled={joinGroupMutation.isPending}>
                    {joinGroupMutation.isPending ? "Joining..." : "Join Group"}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setShowJoinGroup(false)}
                  >
                    Cancel
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        )}

        {/* Groups List */}
        <div className="grid md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <h2 className="text-xl font-semibold">Your Groups</h2>
            {isLoading ? (
              <Card>
                <CardContent className="py-8 text-center text-gray-600">
                  Loading groups...
                </CardContent>
              </Card>
            ) : groups && groups.length > 0 ? (
              groups.map((group: any) => (
                <Card
                  key={group.id}
                  className={`cursor-pointer transition-colors ${
                    selectedGroup === group.id ? "ring-2 ring-blue-500" : ""
                  }`}
                  onClick={() => setSelectedGroup(group.id)}
                >
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="h-12 w-12 bg-blue-100 rounded-full flex items-center justify-center">
                          <Users className="h-6 w-6 text-blue-600" />
                        </div>
                        <div>
                          <CardTitle className="text-lg">{group.name}</CardTitle>
                          <CardDescription>
                            Code: {group.inviteCode}
                          </CardDescription>
                        </div>
                      </div>
                    </div>
                  </CardHeader>
                </Card>
              ))
            ) : (
              <Card>
                <CardContent className="py-8 text-center text-gray-600">
                  No groups yet. Create or join a group to get started.
                </CardContent>
              </Card>
            )}
          </div>

          {/* Members List */}
          <div className="space-y-4">
            <h2 className="text-xl font-semibold">
              {selectedGroup ? "Group Members" : "Select a group"}
            </h2>
            {selectedGroup && members ? (
              <div className="space-y-3">
                {members.map((member: any) => (
                  <Card key={member.id}>
                    <CardContent className="py-4">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className={`h-3 w-3 rounded-full ${getStatusColor(member.status)}`} />
                          <div>
                            <div className="font-medium">{member.username}</div>
                            <div className="text-sm text-gray-600 capitalize">
                              {member.role}
                            </div>
                          </div>
                        </div>
                        {member.latitude && member.longitude && (
                          <div className="flex items-center gap-1 text-sm text-gray-600">
                            <MapPin className="h-4 w-4" />
                            Location tracked
                          </div>
                        )}
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="py-8 text-center text-gray-600">
                  {selectedGroup
                    ? "Loading members..."
                    : "Select a group to view members"}
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </Layout>
  );
}
