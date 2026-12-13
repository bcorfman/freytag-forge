# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2219 | 2812 | 6656 | 8435 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2542.5 | 2688 | 7626.5 | 8064 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2395.5 | 2690 | 7185.5 | 8070 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2403 | 2690 | 7208 | 8070 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
