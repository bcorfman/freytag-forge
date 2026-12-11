# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2199.5 | 2670 | 6597.5 | 8009 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2510.5 | 2629 | 7531.5 | 7887 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2416.5 | 2631 | 7249 | 7893 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2399 | 2631 | 7195 | 7893 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
