import { defineRailway, project, service } from "railway/iac";

// Manages only the two app services; variables stay in the Railway dashboard.
export const partial = "freytag-forge";

export default defineRailway((ctx) => {
  const production = ctx.environment === "production";
  const app = service(production ? "freytag-forge-production" : "freytag-forge-dev", {
    build: { buildEnvironment: "V3", builder: "RAILPACK" },
    start: "uv run uvicorn storygame.web_demo:app --host 0.0.0.0 --port ${PORT:-8000}",
    healthcheck: "/api/v1/health",
    healthcheckTimeout: 120,
    replicas: { "us-east4-eqdc4a": 1 },
    deploy: { sleepApplication: true, restartPolicyType: "ON_FAILURE", restartPolicyMaxRetries: 10 },
    ...(production ? { networking: { privateNetworkEndpoint: "freytag-forge" } } : {}),
  });

  return project("freytag-forge", {
    variables: { managed: false },
    resources: [app],
  });
});
