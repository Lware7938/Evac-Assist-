import { Router } from "express";
import { db } from "../../db";
import { familyGroups, familyMembers, users } from "../../db/schema";
import { requireAuth } from "../middleware";
import { eq, and } from "drizzle-orm";
import { randomBytes } from "crypto";

const router = Router();

// Get user's family groups
router.get("/groups", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;

    const userGroups = await db.query.familyMembers.findMany({
      where: eq(familyMembers.userId, userId),
      with: {
        groupId: true,
      },
    });

    const groups = await db.query.familyGroups.findMany({
      where: eq(familyGroups.ownerId, userId),
    });

    res.json(groups);
  } catch (error) {
    next(error);
  }
});

// Create family group
router.post("/groups", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const { name } = req.body;

    if (!name) {
      return res.status(400).json({ error: "Group name required" });
    }

    // Generate invite code
    const inviteCode = randomBytes(8).toString("hex");

    // Create group
    const [group] = await db.insert(familyGroups).values({
      name,
      ownerId: userId,
      inviteCode,
    }).returning();

    // Add owner as member
    await db.insert(familyMembers).values({
      userId,
      groupId: group.id,
      role: "owner",
    });

    res.json(group);
  } catch (error) {
    next(error);
  }
});

// Get group members
router.get("/groups/:groupId/members", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const groupId = parseInt(req.params.groupId);

    // Check if user is member of group
    const membership = await db.query.familyMembers.findFirst({
      where: and(
        eq(familyMembers.userId, userId),
        eq(familyMembers.groupId, groupId),
      ),
    });

    if (!membership) {
      return res.status(403).json({ error: "Not a member of this group" });
    }

    // Get all members
    const members = await db
      .select({
        id: familyMembers.id,
        userId: familyMembers.userId,
        username: users.username,
        role: familyMembers.role,
        latitude: familyMembers.latitude,
        longitude: familyMembers.longitude,
        status: familyMembers.status,
        lastLocationUpdate: familyMembers.lastLocationUpdate,
      })
      .from(familyMembers)
      .leftJoin(users, eq(familyMembers.userId, users.id))
      .where(eq(familyMembers.groupId, groupId));

    res.json(members);
  } catch (error) {
    next(error);
  }
});

// Update member location
router.patch("/members/:memberId/location", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const memberId = parseInt(req.params.memberId);
    const { latitude, longitude, status } = req.body;

    // Check if user owns this member record
    const member = await db.query.familyMembers.findFirst({
      where: and(
        eq(familyMembers.id, memberId),
        eq(familyMembers.userId, userId),
      ),
    });

    if (!member) {
      return res.status(403).json({ error: "Not authorized" });
    }

    const [updated] = await db
      .update(familyMembers)
      .set({
        latitude,
        longitude,
        status,
        lastLocationUpdate: new Date(),
      })
      .where(eq(familyMembers.id, memberId))
      .returning();

    res.json(updated);
  } catch (error) {
    next(error);
  }
});

// Join group with invite code
router.post("/groups/join", requireAuth, async (req, res, next) => {
  try {
    const userId = req.session.userId!;
    const { inviteCode } = req.body;

    if (!inviteCode) {
      return res.status(400).json({ error: "Invite code required" });
    }

    // Find group
    const group = await db.query.familyGroups.findFirst({
      where: eq(familyGroups.inviteCode, inviteCode),
    });

    if (!group) {
      return res.status(404).json({ error: "Invalid invite code" });
    }

    // Check if already a member
    const existing = await db.query.familyMembers.findFirst({
      where: and(
        eq(familyMembers.userId, userId),
        eq(familyMembers.groupId, group.id),
      ),
    });

    if (existing) {
      return res.status(400).json({ error: "Already a member" });
    }

    // Add as member
    await db.insert(familyMembers).values({
      userId,
      groupId: group.id,
      role: "member",
    });

    res.json(group);
  } catch (error) {
    next(error);
  }
});

export default router;
