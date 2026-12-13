# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2217 | 2812 | 6649.5 | 8435 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2497 | 2643 | 7489.5 | 7927 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2337.5 | 2645 | 7011.5 | 7933 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2357 | 2645 | 7071 | 7933 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
