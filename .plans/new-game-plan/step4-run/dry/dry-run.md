# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2381 | 2691 | 7143 | 8073 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2428 | 2554 | 7284 | 7662 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2359 | 2556 | 7076 | 7668 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2362 | 2556 | 7085.5 | 7668 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
