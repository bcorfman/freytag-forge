# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2161.5 | 2449 | 6483.5 | 7345 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2299 | 2405 | 6896 | 7213 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2063 | 2358 | 6188.5 | 7073 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2071 | 2358 | 6211 | 7073 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
