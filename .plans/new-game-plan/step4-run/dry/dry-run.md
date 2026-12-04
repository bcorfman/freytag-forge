# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2131 | 2378 | 6391 | 7134 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2250 | 2374 | 6749.5 | 7122 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2183 | 2376 | 6548.5 | 7128 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2186 | 2376 | 6556.5 | 7128 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
