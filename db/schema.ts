import { pgTable, text, serial, integer, boolean, timestamp, real, jsonb } from "drizzle-orm/pg-core";
import { createInsertSchema, createSelectSchema } from "drizzle-zod";

// Users table
export const users = pgTable("users", {
  id: serial("id").primaryKey(),
  username: text("username").unique().notNull(),
  password: text("password").notNull(),
  email: text("email"),
  phoneNumber: text("phone_number"),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const insertUserSchema = createInsertSchema(users);
export const selectUserSchema = createSelectSchema(users);

// Family Groups table
export const familyGroups = pgTable("family_groups", {
  id: serial("id").primaryKey(),
  name: text("name").notNull(),
  ownerId: integer("owner_id").references(() => users.id).notNull(),
  inviteCode: text("invite_code").unique(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const insertFamilyGroupSchema = createInsertSchema(familyGroups);
export const selectFamilyGroupSchema = createSelectSchema(familyGroups);

// Family Members table (many-to-many relationship)
export const familyMembers = pgTable("family_members", {
  id: serial("id").primaryKey(),
  userId: integer("user_id").references(() => users.id).notNull(),
  groupId: integer("group_id").references(() => familyGroups.id).notNull(),
  role: text("role").default("member").notNull(), // 'owner' | 'member'
  latitude: real("latitude"),
  longitude: real("longitude"),
  lastLocationUpdate: timestamp("last_location_update"),
  status: text("status").default("safe").notNull(), // 'safe' | 'danger' | 'evacuating' | 'unknown'
  joinedAt: timestamp("joined_at").defaultNow().notNull(),
});

export const insertFamilyMemberSchema = createInsertSchema(familyMembers);
export const selectFamilyMemberSchema = createSelectSchema(familyMembers);

// Evacuation Plans table
export const evacuationPlans = pgTable("evacuation_plans", {
  id: serial("id").primaryKey(),
  groupId: integer("group_id").references(() => familyGroups.id).notNull(),
  name: text("name").notNull(),
  origin: jsonb("origin").notNull(), // { lat, lng, address }
  destination: jsonb("destination").notNull(), // { lat, lng, address }
  route: jsonb("route"), // Google Maps route data
  alternativeRoutes: jsonb("alternative_routes"), // Array of alternative routes
  estimatedDuration: integer("estimated_duration"), // in minutes
  estimatedDistance: real("estimated_distance"), // in kilometers
  hazards: jsonb("hazards"), // Array of hazards along route
  aiRecommendations: text("ai_recommendations"),
  isActive: boolean("is_active").default(false).notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
  updatedAt: timestamp("updated_at").defaultNow().notNull(),
});

export const insertEvacuationPlanSchema = createInsertSchema(evacuationPlans);
export const selectEvacuationPlanSchema = createSelectSchema(evacuationPlans);

// Emergency Checklists table
export const emergencyChecklists = pgTable("emergency_checklists", {
  id: serial("id").primaryKey(),
  userId: integer("user_id").references(() => users.id),
  groupId: integer("group_id").references(() => familyGroups.id),
  title: text("title").notNull(),
  description: text("description"),
  category: text("category").notNull(), // 'hurricane' | 'flood' | 'wildfire' | 'earthquake' | 'general'
  isTemplate: boolean("is_template").default(false).notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const insertEmergencyChecklistSchema = createInsertSchema(emergencyChecklists);
export const selectEmergencyChecklistSchema = createSelectSchema(emergencyChecklists);

// Checklist Items table
export const checklistItems = pgTable("checklist_items", {
  id: serial("id").primaryKey(),
  checklistId: integer("checklist_id").references(() => emergencyChecklists.id).notNull(),
  title: text("title").notNull(),
  description: text("description"),
  isCompleted: boolean("is_completed").default(false).notNull(),
  priority: text("priority").default("medium").notNull(), // 'high' | 'medium' | 'low'
  order: integer("order").default(0).notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const insertChecklistItemSchema = createInsertSchema(checklistItems);
export const selectChecklistItemSchema = createSelectSchema(checklistItems);

// Weather Alerts table
export const weatherAlerts = pgTable("weather_alerts", {
  id: serial("id").primaryKey(),
  alertId: text("alert_id").unique(),
  event: text("event").notNull(),
  severity: text("severity").notNull(), // 'extreme' | 'severe' | 'moderate' | 'minor'
  urgency: text("urgency").notNull(),
  headline: text("headline").notNull(),
  description: text("description").notNull(),
  areas: jsonb("areas"), // Affected areas
  effective: timestamp("effective").notNull(),
  expires: timestamp("expires").notNull(),
  latitude: real("latitude"),
  longitude: real("longitude"),
  isActive: boolean("is_active").default(true).notNull(),
  createdAt: timestamp("created_at").defaultNow().notNull(),
});

export const insertWeatherAlertSchema = createInsertSchema(weatherAlerts);
export const selectWeatherAlertSchema = createSelectSchema(weatherAlerts);

// User Locations table (for tracking history)
export const userLocations = pgTable("user_locations", {
  id: serial("id").primaryKey(),
  userId: integer("user_id").references(() => users.id).notNull(),
  latitude: real("latitude").notNull(),
  longitude: real("longitude").notNull(),
  accuracy: real("accuracy"),
  timestamp: timestamp("timestamp").defaultNow().notNull(),
});

export const insertUserLocationSchema = createInsertSchema(userLocations);
export const selectUserLocationSchema = createSelectSchema(userLocations);

// Export types
export type User = typeof users.$inferSelect;
export type InsertUser = typeof users.$inferInsert;
export type FamilyGroup = typeof familyGroups.$inferSelect;
export type InsertFamilyGroup = typeof familyGroups.$inferInsert;
export type FamilyMember = typeof familyMembers.$inferSelect;
export type InsertFamilyMember = typeof familyMembers.$inferInsert;
export type EvacuationPlan = typeof evacuationPlans.$inferSelect;
export type InsertEvacuationPlan = typeof evacuationPlans.$inferInsert;
export type EmergencyChecklist = typeof emergencyChecklists.$inferSelect;
export type InsertEmergencyChecklist = typeof emergencyChecklists.$inferInsert;
export type ChecklistItem = typeof checklistItems.$inferSelect;
export type InsertChecklistItem = typeof checklistItems.$inferInsert;
export type WeatherAlert = typeof weatherAlerts.$inferSelect;
export type InsertWeatherAlert = typeof weatherAlerts.$inferInsert;
export type UserLocation = typeof userLocations.$inferSelect;
export type InsertUserLocation = typeof userLocations.$inferInsert;
