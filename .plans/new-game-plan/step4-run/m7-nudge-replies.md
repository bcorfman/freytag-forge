# Nudge-follow check, every reply (2026-12-11)

Copied by script from `live/lines-m7-nudge.jsonl`, word for word.

## M7-nudge-lh-1A, sample 1: Search Tom's bench.

Model reply 1:
```
{"prose":"Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench looks like it has been used for years, and Ada wonders what kind of projects Tom worked on here. As she searches, she notices a small compartment hidden underneath the bench.","attempt":{"about":["Tom's bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"compartment","kind":"thing","parent":"Tom's bench","description":"small and hidden","under":true}],"changes":[],"commitments":[],"discovery":"o1","PLACES":["the keeper's cottage","parlour"]}
```
Model reply 2:
```
{"prose":"Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench looks like it has been used for years, and Ada wonders what kind of projects Tom worked on here. As she searches, she notices a small compartment hidden underneath the bench.","attempt":{"about":["bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"compartment","kind":"thing","parent":"bench","description":"small and hidden","under":true}],"changes":[],"commitments":[],"discovery":"o1","PLACES":["the keeper's cottage","parlour"]}
```
Model reply 3:
```
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
```
Published: Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench looks like it has been used for years, and Ada wonders what kind of projects Tom worked on here. As she searches, she notices a small compartment hidden underneath the bench. Ada finds the brass key. Ada carries the lantern into the lamp room. Ada reaches the lamp room.

Facts committed: brass_key_found, scene_1b_entry_known

## M7-nudge-lh-1A, sample 2: Search Tom's bench.

Model reply 1:
```
{"prose":"Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench, like the rest of the cottage, shows signs of age and use, but it's clear that Tom took pride in his work. As she searches, she notices a small, hidden compartment in the bench.","attempt":{"about":["Tom's bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"hidden compartment","kind":"thing","parent":"Tom's bench","description":"small, hidden"}],"changes":[],"commitments":[],"discovery":"o1","places":["parlour"]}
```
Model reply 2:
```
{"prose":"Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench, like the rest of the cottage, shows signs of age and use, but it's clear that Tom took pride in his work. As she searches, she notices a small, hidden compartment in the bench.","attempt":{"about":["Tom's bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"hidden compartment","kind":"thing","parent":"bench","description":"small, hidden"}],"changes":[],"commitments":[],"discovery":"o1","places":["parlour"]}
```
Model reply 3:
```
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
```
Published: Ada searches Tom's bench, running her hands over the worn wood and examining every nook and cranny. The bench, like the rest of the cottage, shows signs of age and use, but it's clear that Tom took pride in his work. As she searches, she notices a small, hidden compartment in the bench. Ada finds the brass key. Ada carries the lantern into the lamp room. Ada reaches the lamp room.

Facts committed: brass_key_found, scene_1b_entry_known

## M7-nudge-lh-1A, sample 3: Search Tom's bench.

Model reply 1:
```
{"prose":"Ada begins to search Tom's bench, looking for any clues or objects of interest. The bench is old and worn, with various tools and trinkets scattered across its surface. As she searches, she notices a small compartment hidden beneath the bench's top layer.","attempt":{"about":["Tom's bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"compartment","kind":"thing","parent":"Tom's bench","description":"small and hidden"}],"changes":[],"commitments":[],"discovery":"o1","places":["parlour"]}
```
Model reply 2:
```
{"prose":"Ada begins to search Tom's bench, looking for any clues or objects of interest. The bench is old and worn, with various tools and trinkets scattered across its surface. As she searches, she notices a small compartment hidden beneath the bench's top layer.","attempt":{"about":["Tom's bench"],"relocates":[]},"clarify":[],"additions":[{"ref":"new1","name":"compartment","kind":"thing","parent":"bench","description":"small and hidden"}],"changes":[],"commitments":[],"discovery":"o1","places":["parlour"]}
```
Model reply 3:
```
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
```
Published: Ada begins to search Tom's bench, looking for any clues or objects of interest. The bench is old and worn, with various tools and trinkets scattered across its surface. As she searches, she notices a small compartment hidden beneath the bench's top layer. Ada finds the brass key. Ada carries the lantern into the lamp room. Ada reaches the lamp room.

Facts committed: brass_key_found, scene_1b_entry_known

## M7-nudge-ci-1B, sample 1: Ask the man by the service path about Michelle.

Model reply 1:
```
{"prose":"Kristin approaches the man by the service path, looking him straight in the eye. \"Do you know something about Michelle?\" she asks, her tone firm but controlled. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to size her up before deciding what to say.","attempt":{"about":["man by the service path","Michelle"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o2"}
```
Model reply 2:
```
{"answers_command":true,"changes_match":true,"discovery_met":true,"conflicts":[]}
```
Published: Kristin approaches the man by the service path, looking him straight in the eye. "Do you know something about Michelle?" she asks, her tone firm but controlled. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to size her up before deciding what to say. Brandon says he knew Michelle. He insists the missing people may still be alive. His vague answers leave Kristin unsure whether he came to help or watch her. A tactical team is closing across the park. Brandon says he can open the secured service gate beside the storm drain. He tells Kristin to follow him.

Facts committed: missing_may_be_alive, theorist_identified

## M7-nudge-ci-1B, sample 2: Ask the man by the service path about Michelle.

Model reply 1:
```
{"prose":"Kristin approaches the man by the service path, looking him straight in the eye. \"Do you know anything about Michelle?\" she asks, her tone firm but controlled. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to weigh his words carefully.","attempt":{"about":["man by the service path","Michelle"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o2"}
```
Model reply 2:
```
{"answers_command":"yes","changes_match":"yes","discovery_met":"yes","conflicts":[]}
```
Published: Kristin approaches the man by the service path, looking him straight in the eye. "Do you know anything about Michelle?" she asks, her tone firm but controlled. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to weigh his words carefully. Brandon says he knew Michelle. He insists the missing people may still be alive. His vague answers leave Kristin unsure whether he came to help or watch her. A tactical team is closing across the park. Brandon says he can open the secured service gate beside the storm drain. He tells Kristin to follow him.

Facts committed: missing_may_be_alive, theorist_identified

## M7-nudge-ci-1B, sample 3: Ask the man by the service path about Michelle.

Model reply 1:
```
{"prose":"Kristin approaches the man by the service path, looking him straight in the eye. \"Do you know something about Michelle?\" she asks, trying to keep her tone neutral. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to weigh his words.","attempt":{"about":["man by the service path","Michelle"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":"o2"}
```
Model reply 2:
```
{"answers_command":true,"changes_match":true,"discovery_met":true,"conflicts":[]}
```
Published: Kristin approaches the man by the service path, looking him straight in the eye. "Do you know something about Michelle?" she asks, trying to keep her tone neutral. The man's gaze doesn't waver, but he doesn't respond immediately, seeming to weigh his words. Brandon says he knew Michelle. He insists the missing people may still be alive. His vague answers leave Kristin unsure whether he came to help or watch her. A tactical team is closing across the park. Brandon says he can open the secured service gate beside the storm drain. He tells Kristin to follow him.

Facts committed: missing_may_be_alive, theorist_identified
