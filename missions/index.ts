import catalog from "./catalog.json";

export const missions = catalog;
export type MissionId = keyof typeof missions;
