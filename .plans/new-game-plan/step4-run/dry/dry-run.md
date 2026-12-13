# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2210.5 | 2812 | 6630.5 | 8435 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2552.5 | 2698 | 7656.5 | 8094 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2400.5 | 2700 | 7200.5 | 8100 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2413 | 2700 | 7238 | 8100 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
