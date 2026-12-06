# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2134.5 | 2385 | 6402 | 7153 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2318.5 | 2437 | 6953.5 | 7309 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2186.5 | 2439 | 6559 | 7315 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2206 | 2439 | 6617 | 7315 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
