# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2349 | 3073 | 7045.5 | 9218 | 0 |
| m3 | 30 | 33 | 1.10 | 2 | 2550 | 2656 | 7649 | 7966 | 0 |
| m4 | 48 | 69 | 1.44 | 3 | 2314 | 2609 | 6941.5 | 7826 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2322 | 2609 | 6964 | 7826 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
