# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2356.5 | 3084 | 7069.5 | 9250 | 0 |
| m3 | 30 | 30 | 1.00 | 1 | 2543 | 2638 | 7628 | 7913 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2307 | 2602 | 6920.5 | 7805 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2315 | 2602 | 6943 | 7805 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
