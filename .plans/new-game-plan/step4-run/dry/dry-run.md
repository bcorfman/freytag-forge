# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2220.5 | 2835 | 6660 | 8505 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2554 | 2700 | 7660.5 | 8098 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2475.5 | 2702 | 7425.5 | 8104 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2414 | 2702 | 7242 | 8104 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
