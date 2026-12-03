# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2356.5 | 2664 | 7068 | 7991 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2401 | 2527 | 7202 | 7580 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2331.5 | 2529 | 6994 | 7586 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2335 | 2529 | 7003.5 | 7586 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
