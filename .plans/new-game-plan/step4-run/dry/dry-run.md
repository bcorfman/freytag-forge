# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2384.5 | 2691 | 7153 | 8073 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2446 | 2578 | 7337 | 7733 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2371 | 2580 | 7112.5 | 7739 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2374 | 2580 | 7120.5 | 7739 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
