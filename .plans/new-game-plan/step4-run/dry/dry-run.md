# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2317 | 2625 | 6950 | 7873 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2362 | 2488 | 7084 | 7462 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2292.5 | 2490 | 6876 | 7468 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2295.5 | 2490 | 6885.5 | 7468 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
