import { sceneCanon } from "../frontend/e2e/roleplay-judge.js";
import { packageCanon } from "./package-canon.mjs";

export { packageCanon } from "./package-canon.mjs";

export function canonForInput(input) {
  return typeof input.package_path === "string" && input.package_path.length > 0
    ? packageCanon(input.scene_id, input.package_path)
    : sceneCanon(input.scene_id);
}
