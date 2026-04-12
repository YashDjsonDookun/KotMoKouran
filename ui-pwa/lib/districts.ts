/** Canonical districts (CEB / Explorer). */
export const DISTRICTS = [
  "Black River",
  "Flacq",
  "Grand Port",
  "Moka",
  "Pamplemousses",
  "Plaines Wilhems",
  "Port Louis",
  "Riviere du Rempart",
  "Savanne",
  "Rodrigues",
] as const;

export type DistrictName = (typeof DISTRICTS)[number];
