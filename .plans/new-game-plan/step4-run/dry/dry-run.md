# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2131 | 2378 | 6391 | 7134 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2312 | 2428 | 6934.5 | 7282 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2183 | 2430 | 6548 | 7288 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2203.5 | 2430 | 6610 | 7288 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
