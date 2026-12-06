| Pair | Strategy | Gold type | Predicted type | Type correct | Claim correct | Explanation (1-5) |
|---|---|---|---|---|---|---|
| pair1 | zero_shot | methodological_disagreement | contradictory_results | no | partial | 3 |
| pair1 | few_shot | methodological_disagreement | methodological_disagreement | yes | yes | 4 |
| pair1 | structured_comparison | methodological_disagreement | contradictory_results | no | partial | 2 |
| pair2 | zero_shot | replication_failure | replication_failure | yes | yes | 4 |
| pair2 | few_shot | replication_failure | replication_failure | yes | partial | 3 |
| pair2 | structured_comparison | replication_failure | replication_failure | yes | yes | 4 |
| pair3 | zero_shot | contradictory_results | contradictory_results | yes | partial | 3 |
| pair3 | few_shot | contradictory_results | contradictory_results | yes | partial | 3 |
| pair3 | structured_comparison | contradictory_results | methodological_disagreement | partial | yes | 2 |

| Strategy | Type correct (of 3) | Mean explanation score |
|---|---|---|
| zero_shot | 2 | 3.3 |
| few_shot | 3 | 3.3 |
| structured_comparison | 1 | 2.7 |
