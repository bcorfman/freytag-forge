# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2346.5 | 3073 | 7037.5 | 9218 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2532.5 | 2638 | 7596 | 7913 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2296.5 | 2591 | 6888.5 | 7773 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2304 | 2591 | 6911 | 7773 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
