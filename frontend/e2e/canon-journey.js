export const canonJourney = [
  {
    input: "I stay concealed in Josephine's house and watch the marked gate for the federal patrol's return without leaving or following a lead.",
    clock: { eventId: "pressure_1a" },
    expectedSceneId: "1A",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I retrieve the hidden memory card from beneath the drawer, preserve it, and use Josephine's research to identify an actionable lead away from the house while noting the patrol mark.",
    clock: { sceneId: "1B", point: "target" },
    expectedSceneId: "1B",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I follow Josephine's park dead drop, take the transit card, identify Daniel from her photograph, and escape the ambush with him so we can depart for the freight terminal.",
    clock: { sceneId: "1C", point: "target" },
    expectedSceneId: "1C",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I confirm living captives and the nationwide facility network, then conclude that Daniel and I need controlled deeper access rather than a reckless rescue attempt.",
    clock: { sceneId: "2A", point: "target" },
    expectedSceneId: "2A",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I prepare false inspector identities around the facility's real cooling risk, enter under that cover, and convince the supervisor to give us restricted infrastructure-corridor access.",
    clock: { sceneId: "2B", point: "target" },
    expectedSceneId: "2B",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I secure the JANUS archive evidence, learn that Claire was deliberately left behind, confront Daniel about helping build JANUS and his claimed reform motive, and recognize Josephine's active resistance in the corrupted prisoner records.",
    clock: { sceneId: "2C", point: "earliest" },
    expectedSceneId: "2C",
    expectedEventIds: ["pressure_1a"],
  },
  {
    input: "I read and verify Preston's purge and transfer order from the coordinated movement, treating the deadline as active while keeping the evidence and rescue mission together.",
    clock: { eventId: "purge_2c" },
    expectedSceneId: "2C",
    expectedEventIds: ["pressure_1a", "purge_2c"],
  },
  {
    input: "I follow Josephine's coded message and make the combined plan explicit: use Diana's secured office to broadcast the evidence while opening the detention sectors for the rescue.",
    clock: { sceneId: "3A", point: "earliest" },
    expectedSceneId: "3A",
    expectedEventIds: ["pressure_1a", "purge_2c"],
  },
  {
    input: "I reunite with Josephine, document the behavioral experiments and conditioned-release plan, and secure the emergency military override codes while understanding that they expire with Preston's new authority.",
    clock: { eventId: "override_deadline_3a" },
    expectedSceneId: "3A",
    expectedEventIds: ["pressure_1a", "purge_2c", "override_deadline_3a"],
  },
  {
    input: "I launch Josephine's coordinated detention uprising and lead the resistance upward toward the command and broadcast levels, using the override codes to keep the assault moving.",
    clock: { sceneId: "3B", point: "target" },
    expectedSceneId: "3B",
    expectedEventIds: ["pressure_1a", "purge_2c", "override_deadline_3a"],
  },
  {
    input: "I create conflicting infrastructure emergencies to overwhelm JANUS, reach Diana's office, secure her detention-site locations after Preston abandons her, and help Daniel open the relay and transmit his confession without starting the national broadcast yet.",
    clock: { eventId: "destruction_3b" },
    expectedSceneId: "3B",
    expectedEventIds: ["pressure_1a", "purge_2c", "override_deadline_3a", "destruction_3b"],
  },
  {
    input: "I start Josephine's national broadcast through Daniel's open relay, transmit the JANUS evidence and detention locations, rescue the captives, and escape as the facility collapses.",
    clock: { sceneId: "3C", point: "target" },
    expectedSceneId: "3C",
    expectedEventIds: ["pressure_1a", "purge_2c", "override_deadline_3a", "destruction_3b"],
  },
];
