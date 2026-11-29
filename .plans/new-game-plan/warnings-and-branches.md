# Warnings and creative branches

Part of [the new game plan](../new-game-plan.md).

## 4. Warnings and creative branches

Use three different outcomes rather than treating every surprising idea as a game break.

1. **Invalid world operation:** an impossible parent, hidden object access, undeclared axis or movement of a fixed thing is rejected deterministically. Player approval does not override a corrupt world graph. Describe a valid failed attempt when possible; preserve the existing free fixed refusal.
2. **Valid action that threatens the authored route:** use existing dependency/unavailable-state checks. Store a pending candidate and explain the actual threatened consequence. Continue commits that exact candidate; go back restores the checkpoint. Neither choice asks the model to generate a different outcome silently.
3. **Possible but consequential change to the setting or narrative:** a model reviewer compares the proposal with the setting's established commitments and bounds, and says whether the **command** or the **draft** causes each conflict. It is not an oracle. A conflict the draft caused is repaired once and never shown to the player; if it persists, the attempt is answered without it. A certain conflict the command caused is repaired so the world pushes back; an uncertain one is recorded only. **Review never prompts the player in this trial.** A fitting new detail needs no review verdict to become real.
4. **Harm to a listed person or thing** (owner, 2026-11-28: a story-level protected list, Josephine first): when the player character's change would incapacitate or destroy one, the engine warns, like outcome 2. It warns, it does not refuse. Harm the draft adds on its own initiative is repaired instead, so the player is never asked to confirm something they did not do. Harm described in prose with no reported change is missed.

*Changed by the fun design (2026-11-28):* the earlier text let an uncertain model-judged departure prompt the player. Ordinary invention would then trigger confirmations, and the reviewer's uncertainty, not the player's choice, would interrupt play. Warnings are plain and in the story's terms: what happens, what it ends, and whether the planned story could still finish. Go back answers with a line that the act was not done. If continuing leaves no route to an ending, the engine says so and the player may keep playing in the world without a goal; the storyline that would follow is unbuilt and unproven (fun.md §8).

The engine computes mandatory review from proposal content: protected deliveries, new NPCs/areas, new lasting commitments and changes touching declared dependencies. It must not rely solely on the proposing model flagging its own output as risky. Calibration must also sample ordinary accepted turns to detect missed material changes and omitted declarations.

After an accepted departure, the engine records which authored transitions are unavailable. It must not pretend the original plot remains achievable. A branch uses the current world, unresolved commitments and setting constraints as its outline. The LLM proposes a short local objective and consequences; the engine accepts and persists them before they become mechanics. It cannot silently rewrite established history or restore a destroyed dependency to force a reunion with the main plot.

Dynamic branch outlines are **new, unproven work**, beyond the current six-operation prototype. Start with one playable detour that can resolve or return, not an infinite autonomous plot planner. A detour is only fun with stakes: its outline carries a local objective, what can be lost, the running clock and an end within two stall windows of its phase. It cannot harm a protected character or use up an authored payoff the main arc still needs. Returning to the main arc requires its prerequisites to hold. Fully open-ended campaign quality is outside the first trial.
