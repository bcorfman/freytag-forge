# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2275 | 3039 | 6823.5 | 9117 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2402.5 | 2508 | 7207 | 7524 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2167 | 2462 | 6499.5 | 7384 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2174 | 2462 | 6522 | 7384 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
