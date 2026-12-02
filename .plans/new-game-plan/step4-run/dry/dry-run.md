# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2287 | 2594 | 6860.5 | 7780 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2332 | 2457 | 6994.5 | 7369 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2263.5 | 2459 | 6790 | 7375 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2267 | 2459 | 6799.5 | 7375 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
