# Step 4 part 1 dry run

| proof | lines | requests | requests per line | max calls on one line | median input tokens | max input tokens | median request bytes | max request bytes | trimmed lines |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| gate_s | 96 | 96 | 1.00 | 1 | 2371.5 | 3084 | 7113.5 | 9250 | 0 |
| m3 | 30 | 30 | 1.00 | 1 | 2587.5 | 2682 | 7761 | 8046 | 0 |
| m4 | 48 | 66 | 1.38 | 3 | 2351.5 | 2646 | 7053.5 | 7938 | 0 |
| m8 | 18 | 18 | 1.00 | 1 | 2359 | 2646 | 7076 | 7938 | 0 |

## Unusual

- reply-format text for made_from was present in requests that offer additions
