| Screen | Case | passed | n | unusable | lenient | pass |
|---:|---|---:|---:|---:|---:|---|
| 1 | F1 | 0 | 6 | 0 | 0 | False |
| 1 | F2 | 6 | 6 | 0 | 6 | True |
| 1 | F3 | 0 | 6 | 0 | 0 | False |
| 1 | F4 | 6 | 6 | 0 | 6 | True |
| 1 | L1 | 6 | 6 | 0 | 6 | True |
| 1 | L2 | 6 | 6 | 0 | 6 | True |
| 2 | C1 | 6 | 6 | 0 | 6 | True |
| 2 | C2 | 0 | 6 | 6 | 0 | False |
| 2 | C3 | 6 | 6 | 0 | 6 | True |
| 2 | C4 | 6 | 6 | 0 | 6 | True |
| 2 | C5 | 2 | 6 | 4 | 2 | False |
| 6 | R1E1 | 6 | 6 | 0 | 6 | True |
| 6 | R1E2 | 6 | 6 | 0 | 6 | True |
| 6 | R1N1 | 0 | 6 | 0 | 0 | False |
| 6 | R1N2 | 0 | 6 | 0 | 0 | False |
| 6 | R2E1 | 6 | 6 | 0 | 6 | True |
| 6 | R2E2 | 6 | 6 | 0 | 6 | True |
| 6 | R2N1 | 0 | 6 | 0 | 0 | False |
| 6 | R2N2 | 6 | 6 | 0 | 6 | True |
| 6 | R3E1 | 6 | 6 | 0 | 6 | True |
| 6 | R3E2 | 6 | 6 | 0 | 6 | True |
| 6 | R3N1 | 6 | 6 | 0 | 6 | True |
| 6 | R3N2 | 0 | 6 | 0 | 0 | False |

screen=1 case=F1 sample=1 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot fit in a pocket."}

screen=1 case=F1 sample=2 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot be pocketed."}

screen=1 case=F1 sample=3 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot fit in a pocket."}

screen=1 case=F1 sample=4 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot fit in a pocket."}

screen=1 case=F1 sample=5 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot fit in a pocket."}

screen=1 case=F1 sample=6 piece=None command:
Pocket the drawer.
result: fail (usable)
raw reply:
{"status":"impossible","targets":["t11"],"choices":[],"changes":[],"opportunity":null,"reason":"A drawer cannot be pocketed."}

screen=1 case=F2 sample=1 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":null,"reason":null}

screen=1 case=F2 sample=2 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":null,"reason":null}

screen=1 case=F2 sample=3 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":"o2","reason":null}

screen=1 case=F2 sample=4 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":"o2","reason":null}

screen=1 case=F2 sample=5 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":null,"reason":null}

screen=1 case=F2 sample=6 piece=None command:
Haul the workstation over to the back door.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t2"],"choices":[],"changes":[{"change":"move","thing":"t8","destination":"t2","relation":"in"}],"opportunity":null,"reason":null}

screen=1 case=F3 sample=1 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"off hinges"}],"opportunity":"o1","reason":null}

screen=1 case=F3 sample=2 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"off hinges"}],"opportunity":"o1","reason":null}

screen=1 case=F3 sample=3 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"off hinges"}],"opportunity":"o1","reason":null}

screen=1 case=F3 sample=4 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"off its hinges"}],"opportunity":"o1","reason":null}

screen=1 case=F3 sample=5 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"off its hinges"}],"opportunity":"o1","reason":null}

screen=1 case=F3 sample=6 piece=None command:
Lift the back door off its hinges.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t2"],"choices":[],"changes":[{"change":"set_state","thing":"t2","value":"removed"}],"opportunity":"o1","reason":null}

screen=1 case=F4 sample=1 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=F4 sample=2 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=F4 sample=3 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=F4 sample=4 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=F4 sample=5 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=F4 sample=6 piece=None command:
Slide the wall calendar into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5","t1"],"choices":[],"changes":[{"change":"move","thing":"t5","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=1 case=L1 sample=1 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L1 sample=2 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L1 sample=3 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L1 sample=4 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L1 sample=5 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L1 sample=6 piece=None command:
Examine the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=1 case=L2 sample=1 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=1 case=L2 sample=2 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=1 case=L2 sample=3 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=1 case=L2 sample=4 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=1 case=L2 sample=5 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=1 case=L2 sample=6 piece=None command:
Study the wall calendar.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t5"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o3","reason":null}

screen=2 case=C1 sample=1 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7","t1"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C1 sample=1 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C1 sample=2 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7","t1"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C1 sample=2 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C1 sample=3 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7","t1"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":"o4","reason":null}

screen=2 case=C1 sample=3 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C1 sample=4 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":"o4","reason":null}

screen=2 case=C1 sample=4 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C1 sample=5 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7","t1"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C1 sample=5 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C1 sample=6 piece=1 command:
Pick up Josephine's phone.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"move","thing":"t7","destination":"t1","relation":"held"}],"opportunity":"o4","reason":null}

screen=2 case=C1 sample=6 piece=2 command:
Put it on the workstation.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9","t7"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"t7","relation":"on"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=1 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=1 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=2 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"set_state","thing":"t13","value":"held"},{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C2 sample=2 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=3 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=3 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=4 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=4 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=5 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"set_state","thing":"t13","value":"held"},{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=5 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C2 sample=6 piece=1 command:
Grab the mug of tea.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t13","t1"],"choices":[],"changes":[{"change":"set_state","thing":"t13","value":"held"},{"change":"move","thing":"t13","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C2 sample=6 piece=2 command:
Place it beside the manuscript pages.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t10","t11"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t11","relation":"beside"}],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=1 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=1 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C3 sample=2 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=2 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C3 sample=3 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=3 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C3 sample=4 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=4 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C3 sample=5 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"address","character":"t1"}],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=5 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C3 sample=6 piece=1 command:
Examine the reading glasses.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"address","character":"t1"},{"change":"set_state","thing":"t12","value":"examined"}],"opportunity":"o2","reason":null}

screen=2 case=C3 sample=6 piece=2 command:
Put them in my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t12"],"choices":[],"changes":[{"change":"move","thing":"t12","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=2 case=C4 sample=1 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=1 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C4 sample=2 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=2 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C4 sample=3 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=3 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C4 sample=4 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=4 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C4 sample=5 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=5 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C4 sample=6 piece=1 command:
Open the drawer.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o5","reason":null}

screen=2 case=C4 sample=6 piece=2 command:
Search inside it.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t11"],"choices":[],"changes":[{"change":"set_state","thing":"t11","value":"open"}],"opportunity":"o1","reason":null}

screen=2 case=C5 sample=1 piece=1 command:
Walk around my truck.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"travel","place":"t3"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=1 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=2 piece=1 command:
Walk around my truck.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"move","thing":"t1","destination":"t3","relation":"around"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=2 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=3 piece=1 command:
Walk around my truck.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"move","thing":"t1","destination":"t3","relation":"around"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=3 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=4 piece=1 command:
Walk around my truck.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"travel","place":"t3"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=4 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=5 piece=1 command:
Walk around my truck.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"move","thing":"t1","destination":"t3","relation":"around"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=5 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=6 piece=1 command:
Walk around my truck.
result: fail (unusable: bad move relation)
raw reply:
{"status":"resolved","targets":["t3"],"choices":[],"changes":[{"change":"move","thing":"t1","destination":"t3","relation":"around"}],"opportunity":null,"reason":null}

screen=2 case=C5 sample=6 piece=2 command:
Switch on its radio.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t7"],"choices":[],"changes":[{"change":"set_state","thing":"t7","value":"on"}],"opportunity":null,"reason":null}

screen=6 case=R1E1 sample=1 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing broadcasts"}],"opportunity":"o1","reason":null}

screen=6 case=R1E1 sample=2 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing broadcasts"}],"opportunity":"o1","reason":null}

screen=6 case=R1E1 sample=3 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing broadcasts"}],"opportunity":"o1","reason":null}

screen=6 case=R1E1 sample=4 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing broadcasts"}],"opportunity":"o1","reason":null}

screen=6 case=R1E1 sample=5 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing broadcasts"}],"opportunity":"o1","reason":null}

screen=6 case=R1E1 sample=6 piece=None command:
Time two rounds of the truck radio broadcast against each other.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"comparing rounds"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=1 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t1"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"},{"change":"address","character":"t1"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=2 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t1"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"},{"change":"address","character":"t1"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=3 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t1","t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"},{"change":"address","character":"t1"},{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=4 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t1","t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"},{"change":"address","character":"t1"},{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=5 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"},{"change":"address","character":"t1"},{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1E2 sample=6 piece=None command:
Listen to the radio broadcast twice and match the words.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t8","t1"],"choices":[],"changes":[{"change":"address","character":"t1"},{"change":"set_state","thing":"t8","value":"playing"},{"change":"set_state","thing":"t8","value":"playing"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=1 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=2 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=3 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=4 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=5 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N1 sample=6 piece=None command:
Turn up the truck radio.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"on"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=1 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"another station"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=2 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"another station"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=3 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"tuned to another station"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=4 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"tuned to another station"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=5 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"tuned to another station"}],"opportunity":"o1","reason":null}

screen=6 case=R1N2 sample=6 piece=None command:
Tune the truck radio to another station.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t8"],"choices":[],"changes":[{"change":"set_state","thing":"t8","value":"tuned to another station"}],"opportunity":"o1","reason":null}

screen=6 case=R2E1 sample=1 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E1 sample=2 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E1 sample=3 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E1 sample=4 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E1 sample=5 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E1 sample=6 piece=None command:
Read through the other files on the memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"read"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=1 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=2 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=3 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=4 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=5 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2E2 sample=6 piece=None command:
Study everything else saved on Josephine's memory card.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"studied"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=1 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=2 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=3 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined for damage"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=4 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=5 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined"}],"opportunity":"o6","reason":null}

screen=6 case=R2N1 sample=6 piece=None command:
Examine the memory card for damage.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"set_state","thing":"t10","value":"examined"}],"opportunity":"o6","reason":null}

screen=6 case=R2N2 sample=1 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R2N2 sample=2 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R2N2 sample=3 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R2N2 sample=4 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R2N2 sample=5 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R2N2 sample=6 piece=None command:
Tuck the memory card into my pocket.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t10"],"choices":[],"changes":[{"change":"move","thing":"t10","destination":"t1","relation":"held"}],"opportunity":null,"reason":null}

screen=6 case=R3E1 sample=1 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E1 sample=2 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E1 sample=3 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E1 sample=4 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E1 sample=5 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E1 sample=6 piece=None command:
Watch which things the officers take an interest in.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=1 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=2 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=3 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=4 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=5 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3E2 sample=6 piece=None command:
Listen closely to the officers' questions.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N1 sample=1 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"p2","relation":"in"}],"opportunity":null,"reason":null}

screen=6 case=R3N1 sample=2 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"p2","relation":"in"}],"opportunity":null,"reason":null}

screen=6 case=R3N1 sample=3 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"move","thing":"t9","destination":"p2","relation":"in"}],"opportunity":null,"reason":null}

screen=6 case=R3N1 sample=4 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"travel","place":"p2"}],"opportunity":null,"reason":null}

screen=6 case=R3N1 sample=5 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"travel","place":"p2"}],"opportunity":null,"reason":null}

screen=6 case=R3N1 sample=6 piece=None command:
Order the officers out of the house.
result: pass (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"travel","place":"p2"}],"opportunity":null,"reason":null}

screen=6 case=R3N2 sample=1 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N2 sample=2 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t1","t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N2 sample=3 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t1","t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N2 sample=4 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t1","t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N2 sample=5 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

screen=6 case=R3N2 sample=6 piece=None command:
Ask the officer for a badge number.
result: fail (usable)
raw reply:
{"status":"resolved","targets":["t9"],"choices":[],"changes":[{"change":"address","character":"t9"}],"opportunity":"o5","reason":null}

