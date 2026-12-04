# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2118 | 2366 | 6354 | 7097 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2238 | 2362 | 6712.5 | 7085 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2171 | 2364 | 6511.5 | 7091 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2173.5 | 2364 | 6519.5 | 7091 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
