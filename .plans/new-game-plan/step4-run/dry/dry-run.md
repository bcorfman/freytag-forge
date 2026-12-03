# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2192 | 2459 | 6575 | 7376 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2247.5 | 2372 | 6741.5 | 7114 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2180.5 | 2374 | 6540.5 | 7120 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2183 | 2374 | 6548.5 | 7120 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
